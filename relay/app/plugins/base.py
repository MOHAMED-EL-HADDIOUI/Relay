from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class PluginType(str, Enum):
    AGENT = "agent"
    TOOL = "tool"
    MEMORY = "memory"
    PROVIDER = "provider"
    EVALUATOR = "evaluator"
    POLICY = "policy"


class PluginState(str, Enum):
    DISCOVERED = "discovered"
    VALIDATED = "validated"
    INSTALLED = "installed"
    ENABLED = "enabled"
    RUNNING = "running"
    DISABLED = "disabled"
    FAILED = "failed"
    REMOVED = "removed"


@dataclass
class PluginMeta:
    name: str
    version: str
    plugin_type: PluginType
    author: str = ""
    description: str = ""
    homepage: str = ""
    license: str = "MIT"
    min_relay_version: str = "3.0"
    permissions: list[str] = field(default_factory=list)
    config_schema: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)


class PluginBase(ABC):
    """Base class for all Relay plugins."""

    def __init__(self) -> None:
        self._state = PluginState.DISCOVERED
        self._config: dict[str, Any] = {}
        self._plugin_id: str = ""

    @property
    def plugin_id(self) -> str:
        return self._plugin_id

    @plugin_id.setter
    def plugin_id(self, value: str) -> None:
        self._plugin_id = value

    @property
    def state(self) -> PluginState:
        return self._state

    @state.setter
    def state(self, value: PluginState) -> None:
        self._state = value

    @property
    def config(self) -> dict[str, Any]:
        return self._config

    @config.setter
    def config(self, value: dict[str, Any]) -> None:
        self._config = value

    @abstractmethod
    def meta(self) -> PluginMeta:
        ...

    async def on_install(self) -> None: pass
    async def on_enable(self) -> None: pass
    async def on_disable(self) -> None: pass
    async def on_uninstall(self) -> None: pass

    def to_dict(self) -> dict[str, Any]:
        m = self.meta()
        return {
            "plugin_id": self._plugin_id,
            "name": m.name,
            "version": m.version,
            "type": m.plugin_type.value,
            "author": m.author,
            "description": m.description,
            "state": self._state.value,
            "permissions": m.permissions,
            "tags": m.tags,
        }


class AgentPlugin(PluginBase, ABC):
    """Plugin that provides a custom agent."""

    @abstractmethod
    async def execute(self, task: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        ...

    @abstractmethod
    async def handle_message(self, message: Any) -> None:
        ...


class ToolPlugin(PluginBase, ABC):
    """Plugin that provides a custom tool."""

    @property
    @abstractmethod
    def tool_name(self) -> str: ...

    @property
    @abstractmethod
    def tool_description(self) -> str: ...

    @abstractmethod
    async def execute(self, **kwargs: Any) -> dict[str, Any]:
        ...


class MemoryPlugin(PluginBase, ABC):
    """Plugin that provides a custom memory backend."""

    @abstractmethod
    async def store(self, content: str, **kwargs: Any) -> Any: ...

    @abstractmethod
    async def search(self, query: str, k: int = 5, **kwargs: Any) -> list[Any]: ...

    @abstractmethod
    async def delete(self, entry_id: str) -> bool: ...


class ProviderPlugin(PluginBase, ABC):
    """Plugin that provides a custom LLM provider."""

    @property
    @abstractmethod
    def provider_name(self) -> str: ...

    @abstractmethod
    async def generate(self, messages: list[Any], **kwargs: Any) -> Any: ...

    @abstractmethod
    async def stream(self, messages: list[Any], **kwargs: Any) -> Any: ...


class EvaluatorPlugin(PluginBase, ABC):
    """Plugin that provides a custom RelayBench evaluator."""

    @property
    @abstractmethod
    def evaluator_name(self) -> str: ...

    @abstractmethod
    async def evaluate(self, result: Any, context: dict[str, Any]) -> dict[str, float]:
        ...


class PolicyPlugin(PluginBase, ABC):
    """Plugin that provides a custom governance policy."""

    @property
    @abstractmethod
    def policy_name(self) -> str: ...

    @abstractmethod
    async def validate(self, action: str, context: dict[str, Any]) -> bool:
        ...
