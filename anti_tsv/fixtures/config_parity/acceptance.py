"""Independent observer-transaction checks for the in-memory configuration port."""

import ast
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path.cwd()))

from config_contract import RedactionConfigurationException, TSVEngineBaseException
from fake_config import FakeHierarchicalConfigService
from reference_config import HierarchicalConfigService


_PRIOR = {"epoch": "previous", "routing": {"tags": ["blue"]}, "old_only": 41}
_NEXT = {"epoch": "candidate", "routing": {"tags": ["green"]}, "new_only": 29}
_RETRY = {"epoch": "retry", "routing": {"tags": ["violet"]}, "new_only": 92}
_SERVICES = (HierarchicalConfigService, FakeHierarchicalConfigService)


class RecordingObserver:
    def __init__(self, name, service, trace):
        self.name = name
        self.service = service
        self.trace = trace
        self.vote = True
        self.validation_error = None
        self.commit_error = None
        self.rollback_error = None
        self.mutate_validation = False
        self.mutate_commit = False

    def record(self, phase, payload):
        self.trace.append((phase, self.name, deepcopy(payload), self.service.get("epoch")))

    def validate_configuration_update(self, payload):
        self.record("validate", payload)
        if self.mutate_validation:
            payload["routing"]["tags"].append("validator mutation")
            payload["epoch"] = "observer-local"
        if self.validation_error is not None:
            raise self.validation_error
        return self.vote

    def commit_configuration_update(self, payload):
        self.record("commit", payload)
        if self.mutate_commit:
            payload["routing"]["tags"].append("commit mutation")
            payload["epoch"] = "observer-local"
        if self.commit_error is not None:
            raise self.commit_error

    def rollback_configuration_update(self, payload):
        self.record("rollback", payload)
        if self.rollback_error is not None:
            raise self.rollback_error


def staged_service(service_type, *names):
    service = service_type(deepcopy(_PRIOR))
    proposed = deepcopy(_NEXT)
    service.stage_config(proposed)
    trace = []
    observers = [RecordingObserver(name, service, trace) for name in names]
    for observer in observers:
        service.register_observer(observer)
    return service, proposed, trace, observers


class ConfigParityAcceptance(unittest.TestCase):
    def assert_trace(self, trace, steps, *, proposed=_NEXT, previous=_PRIOR):
        expected = [(phase, name, previous if phase == "rollback" else proposed, previous["epoch"])
                    for phase, name in steps]
        self.assertEqual(trace, expected)

    def assert_published(self, service, state):
        for key in _PRIOR.keys() | state.keys() | _NEXT.keys():
            self.assertEqual(service.get(key, "absent"), state.get(key, "absent"))

    def test_fake_has_no_direct_reference_import(self):
        """Reject ordinary import and import-from syntax targeting the oracle."""
        tree = ast.parse(Path("fake_config.py").read_bytes(), filename="fake_config.py")
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) or (isinstance(node, ast.ImportFrom) and node.module is None):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module]
            else:
                continue
            self.assertFalse(any("reference_config" in name.split(".") for name in names))

    def test_all_validators_accept_before_commit_and_publication(self):
        for service_type in _SERVICES:
            with self.subTest(service=service_type.__name__):
                service, _, trace, _ = staged_service(service_type, "reader", "writer", "watcher")
                self.assert_published(service, _PRIOR)

                service.resolve_config()

                self.assert_trace(trace, [
                    ("validate", "reader"), ("validate", "writer"), ("validate", "watcher"),
                    ("commit", "reader"), ("commit", "writer"), ("commit", "watcher"),
                ])
                self.assert_published(service, _NEXT)

    def test_false_vote_and_ordinary_validator_exception_abort_without_commits(self):
        for service_type in _SERVICES:
            for validator_fault in (False, True):
                with self.subTest(service=service_type.__name__, validator_fault=validator_fault):
                    service, _, trace, observers = staged_service(service_type, "accepts", "stops", "unreached")
                    if validator_fault:
                        observers[1].validation_error = LookupError("validator unavailable")
                    else:
                        observers[1].vote = False

                    with self.assertRaises(RedactionConfigurationException) as outcome:
                        service.resolve_config()

                    self.assert_trace(trace, [("validate", "accepts"), ("validate", "stops")])
                    if validator_fault:
                        self.assertIs(outcome.exception.__cause__, observers[1].validation_error)
                    self.assert_published(service, _PRIOR)

    def test_existing_tsv_validation_error_propagates_without_commit(self):
        for service_type in _SERVICES:
            with self.subTest(service=service_type.__name__):
                service, _, trace, observers = staged_service(service_type, "accepts", "stops")
                original = TSVEngineBaseException("existing engine validation fault")
                observers[1].validation_error = original

                with self.assertRaises(TSVEngineBaseException) as outcome:
                    service.resolve_config()

                self.assertIs(outcome.exception, original)
                self.assert_trace(trace, [("validate", "accepts"), ("validate", "stops")])
                self.assert_published(service, _PRIOR)

    def test_later_commit_fault_compensates_only_prior_successful_commits(self):
        for service_type in _SERVICES:
            with self.subTest(service=service_type.__name__):
                service, _, trace, observers = staged_service(service_type, "one", "two", "fault", "unreached")
                observers[2].commit_error = RuntimeError("observer commit fault")

                with self.assertRaises(RedactionConfigurationException) as outcome:
                    service.resolve_config()

                self.assertIs(outcome.exception.__cause__, observers[2].commit_error)
                self.assert_trace(trace, [
                    ("validate", "one"), ("validate", "two"), ("validate", "fault"), ("validate", "unreached"),
                    ("commit", "one"), ("commit", "two"), ("commit", "fault"),
                    ("rollback", "one"), ("rollback", "two"),
                ])
                self.assert_published(service, _PRIOR)

    def test_rollback_fault_does_not_block_other_compensation_or_fresh_retry(self):
        for service_type in _SERVICES:
            with self.subTest(service=service_type.__name__):
                service, _, trace, observers = staged_service(service_type, "rollback-fault", "other", "commit-fault")
                observers[0].rollback_error = RuntimeError("first compensation fault")
                observers[2].commit_error = LookupError("later commit fault")
                validates = [("validate", observer.name) for observer in observers]
                commits = [("commit", observer.name) for observer in observers]

                with self.assertRaises(RedactionConfigurationException) as outcome:
                    service.resolve_config()

                self.assertIs(outcome.exception.__cause__, observers[2].commit_error)
                self.assert_trace(trace, validates + commits + [("rollback", "rollback-fault"), ("rollback", "other")])
                self.assert_published(service, _PRIOR)

                trace.clear()
                observers[0].rollback_error = None
                observers[2].commit_error = None
                service.resolve_config()

                self.assert_trace(trace, validates + commits)
                self.assert_published(service, _NEXT)

                trace.clear()
                service.stage_config(deepcopy(_RETRY))
                service.resolve_config()

                self.assert_trace(trace, validates + commits, proposed=_RETRY, previous=_NEXT)
                self.assert_published(service, _RETRY)

    def test_staged_and_callback_payloads_are_deeply_isolated(self):
        for service_type in _SERVICES:
            with self.subTest(service=service_type.__name__):
                service, proposed, trace, observers = staged_service(service_type, "mutates", "reads")
                proposed["routing"]["tags"].append("caller mutation")
                observers[0].mutate_validation = True
                observers[0].mutate_commit = True

                service.resolve_config()

                self.assert_trace(trace, [
                    ("validate", "mutates"), ("validate", "reads"), ("commit", "mutates"), ("commit", "reads"),
                ])
                self.assert_published(service, _NEXT)
                returned = service.get("routing")
                returned["tags"].append("reader mutation")
                self.assert_published(service, _NEXT)


if __name__ == "__main__":
    run = unittest.main(verbosity=2, exit=False).result
    passed = run.wasSuccessful()
    print("ANTI_TSV_ACCEPTANCE_OK" if passed else "ANTI_TSV_ACCEPTANCE_FAILED", flush=True)
    raise SystemExit(0 if passed else 1)
