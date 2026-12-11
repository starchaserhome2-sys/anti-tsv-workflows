"""Shared in-memory configuration boundary for the contract exercise."""

from collections.abc import Mapping
import copy
from threading import RLock
from typing import Any, Protocol, runtime_checkable


class TSVEngineBaseException(Exception):
    """Base for typed configuration failures in this fixture."""


class RedactionConfigurationException(TSVEngineBaseException):
    """A configuration transaction failed."""


@runtime_checkable
class ConfigObserverProtocol(Protocol):
    def validate_configuration_update(self, proposed_config: Mapping[str, Any]) -> bool:
        ...

    def commit_configuration_update(self, proposed_config: Mapping[str, Any]) -> None:
        ...

    def rollback_configuration_update(self, previous_config: Mapping[str, Any]) -> None:
        ...


class ConfigServiceState:
    """Keep staging, observer registration, and committed reads in memory."""

    def __init__(self, initial_config: Mapping[str, Any] | None = None) -> None:
        self._lock = RLock()
        self._config_registry = copy.deepcopy(dict(initial_config or {}))
        self._storage = copy.deepcopy(self._config_registry)
        self._observers: list[ConfigObserverProtocol] = []
        self._resolve_count = 0

    def stage_config(self, proposed_config: Mapping[str, Any]) -> None:
        with self._lock:
            self._storage = copy.deepcopy(dict(proposed_config))

    def register_observer(self, observer: ConfigObserverProtocol) -> None:
        if not isinstance(observer, ConfigObserverProtocol):
            raise TypeError("Observer must implement the configuration callbacks")
        with self._lock:
            if observer not in self._observers:
                self._observers.append(observer)

    def unregister_observer(self, observer: ConfigObserverProtocol) -> bool:
        with self._lock:
            if observer in self._observers:
                self._observers.remove(observer)
                return True
            return False

    def get(self, key: str, default_val: object | None = None) -> Any:
        with self._lock:
            return copy.deepcopy(self._config_registry.get(key, default_val))
