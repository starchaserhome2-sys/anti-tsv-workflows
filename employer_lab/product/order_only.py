"""Partial candidate. All votes precede writes, but a late write can split the rollout."""

from copy import deepcopy

from config_contract import ConfigServiceState, RedactionConfigurationException


class FakeHierarchicalConfigService(ConfigServiceState):
    def resolve_config(self) -> None:
        with self._lock:
            self._resolve_count += 1
            staged = deepcopy(self._storage)
            for observer in self._observers:
                if not observer.validate_configuration_update(staged):
                    raise RedactionConfigurationException("Configuration rejected")
            for observer in self._observers:
                observer.commit_configuration_update(staged)
            self._config_registry = staged
