"""In-memory test double for configuration transactions."""

import copy

from config_contract import ConfigServiceState


class FakeHierarchicalConfigService(ConfigServiceState):
    def resolve_config(self) -> None:
        with self._lock:
            self._resolve_count += 1
            staged_snapshot = copy.deepcopy(self._storage)
            observers_copy = list(self._observers)

        for observer in observers_copy:
            if observer.validate_configuration_update(staged_snapshot):
                observer.commit_configuration_update(staged_snapshot)

        with self._lock:
            self._config_registry = copy.deepcopy(staged_snapshot)
