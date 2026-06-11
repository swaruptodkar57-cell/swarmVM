"""Base agent types for SwarmVM."""

from dataclasses import dataclass, field
from typing import Any, Optional

from vm.memory import AgentMemory


@dataclass
class AgentMessage:
    sender: str
    recipient: str
    stack_snapshot: list
    task: str
    metadata: dict = field(default_factory=dict)


class Agent:
    def __init__(self, name: str, tools: dict, transpiler=None) -> None:
        self.name = name
        self.tools = tools
        self.transpiler = transpiler
        self.memory = AgentMemory()
        self.inbox: list[AgentMessage] = []

    def load_memory(self, data: dict) -> None:
        self.memory.load(data)

    def has_transpiler(self) -> bool:
        return self.transpiler is not None

    def __repr__(self) -> str:
        return f"Agent(name={self.name!r}, tools={list(self.tools.keys())!r})"
