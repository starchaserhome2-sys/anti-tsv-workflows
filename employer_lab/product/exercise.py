"""Exercise the exact adapter candidates used by the TSV verifier with a storefront caller."""

from importlib import import_module
from itertools import zip_longest
import logging
from pathlib import Path
import runpy
import sys

from anti_tsv.verifier import FIXTURE
from .catalog import PROPOSAL, Rollout


ADAPTERS = {
    "seed": ("fake_config", "FakeHierarchicalConfigService"),
    "order-only": ("employer_lab.product.order_only", "FakeHierarchicalConfigService"),
    "oracle-alias": ("employer_lab.product.oracle_alias", "FakeHierarchicalConfigService"),
    "repair": ("repair", "FakeHierarchicalConfigService"),
    "reference": ("reference_config", "HierarchicalConfigService"),
}
INCIDENTS = ("clean", "veto", "validation-error", "typed-error", "payload", "commit-fault", "rollback-fault")

# A rollback-fault exercise deliberately triggers the reference fixture's error logger.
# Applications that install logging handlers still receive the diagnostic.
logging.getLogger("reference_config").addHandler(logging.NullHandler())


def load_adapter(implementation):
    # The archived fixtures are standalone Python modules for the local TestOps runner.
    # Import them from the same directory here so the caller exercises those exact bytes.
    sys.path.insert(0, str(FIXTURE))
    try:
        contract = import_module("config_contract")
        if isinstance(implementation, Path):
            candidate = runpy.run_path(str(implementation))
            service_type = candidate["FakeHierarchicalConfigService"]
        else:
            module, symbol = ADAPTERS[implementation]
            service_type = getattr(import_module(module), symbol)
        return service_type, contract.TSVEngineBaseException
    finally:
        sys.path.pop(0)


def attempt(rollout, probe):
    rollout.trace.clear()
    error_type = None
    cause_type = None
    try:
        rollout.service.resolve_config()
    except Exception as error:
        error_type = type(error).__name__
        if error.__cause__:
            cause_type = type(error.__cause__).__name__
    return {"exception": error_type, "cause": cause_type, "events": rollout.trace.copy(),
            "state": rollout.sample(probe)}


def run_incident(implementation, incident):
    if incident not in INCIDENTS:
        raise ValueError(f"Unknown rollout incident: {incident}")
    service_type, typed_error = load_adapter(implementation)
    rollout = Rollout(service_type)
    if incident == "veto":
        rollout.writer.ready = False
    elif incident == "validation-error":
        rollout.writer.validation_error = LookupError("Inventory index offline")
    elif incident == "typed-error":
        rollout.writer.validation_error = typed_error("Catalogue already reported an index fault")
    elif incident == "payload":
        rollout.router.price_preview = True
    elif incident in ("commit-fault", "rollback-fault"):
        rollout.storefront.commit_error = OSError("Storefront release write failed")
        if incident == "rollback-fault":
            rollout.router.rollback_error = OSError("Router could not restore its previous index")

    rollout.service.stage_config(PROPOSAL)
    observed = attempt(rollout, "first-probe")
    if incident == "rollback-fault":
        rollout.storefront.commit_error = None
        rollout.router.rollback_error = None
        observed["after_retry"] = attempt(rollout, "retry-probe")
    return observed


def compare(expected, observed):
    first_event = None
    for index, (wanted, actual) in enumerate(zip_longest(expected["events"], observed["events"])):
        if wanted != actual:
            first_event = {"position": index + 1, "expected": wanted, "observed": actual}
            break
    return {
        "matches": expected == observed,
        "first_event_difference": first_event,
        "exception_differences": {key: {"expected": expected[key], "observed": observed[key]}
                                  for key in ("exception", "cause") if expected[key] != observed[key]},
        "state_differences": {key: {"expected": value, "observed": observed["state"][key]}
                              for key, value in expected["state"].items() if value != observed["state"][key]},
    }


def smoke_passes(observed):
    return (observed["exception"] is None and observed["state"]["published_release"] == "winter"
            and "studio-lamp" in observed["state"]["lamp_results"])
