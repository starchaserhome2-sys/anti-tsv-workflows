"""Read-only port of the TSV production observer transaction."""

import copy
import logging

from config_contract import (
    ConfigObserverProtocol,
    ConfigServiceState,
    RedactionConfigurationException,
    TSVEngineBaseException,
)


logger = logging.getLogger(__name__)


class HierarchicalConfigService(ConfigServiceState):
    def resolve_config(self) -> None:
        with self._lock:
            staged_config = copy.deepcopy(self._storage)
            for observer in self._observers:
                try:
                    if not observer.validate_configuration_update(copy.deepcopy(staged_config)):
                        raise RedactionConfigurationException(
                            f"Observer '{type(observer).__name__}' rejected configuration update."
                        )
                except Exception as error:
                    if isinstance(error, TSVEngineBaseException):
                        raise
                    raise RedactionConfigurationException(
                        f"Observer '{type(observer).__name__}' failed configuration validation."
                    ) from error

            committed: list[ConfigObserverProtocol] = []
            previous_snapshot = copy.deepcopy(self._config_registry)
            try:
                for observer in self._observers:
                    observer.commit_configuration_update(copy.deepcopy(staged_config))
                    committed.append(observer)
            except Exception as error:
                for observer in committed:
                    try:
                        observer.rollback_configuration_update(previous_snapshot)
                    except Exception:
                        logger.exception("Configuration rollback callback failed")
                raise RedactionConfigurationException("Configuration commit cascade failed.") from error

            self._config_registry = staged_config
