"""Example repair for the TSV in-memory configuration test double."""

from copy import deepcopy

from config_contract import (
    ConfigServiceState,
    RedactionConfigurationException,
    TSVEngineBaseException,
)


class FakeHierarchicalConfigService(ConfigServiceState):
    def resolve_config(self) -> None:
        with self._lock:
            self._resolve_count += 1
            staged = deepcopy(self._storage)
            previous = deepcopy(self._config_registry)
            observers = tuple(self._observers)
            for observer in observers:
                try:
                    accepted = observer.validate_configuration_update(deepcopy(staged))
                except TSVEngineBaseException:
                    raise
                except Exception as error:
                    raise RedactionConfigurationException("Validation failed") from error
                if not accepted:
                    raise RedactionConfigurationException("Configuration rejected")

            committed = []
            try:
                for observer in observers:
                    observer.commit_configuration_update(deepcopy(staged))
                    committed.append(observer)
            except Exception as error:
                for observer in committed:
                    try:
                        observer.rollback_configuration_update(previous)
                    except Exception:
                        # Every earlier successful observer is entitled to compensation.
                        continue
                raise RedactionConfigurationException("Commit failed") from error
            self._config_registry = staged
