"""Multi-agent swarm orchestrator."""

from dataclasses import dataclass, field
from typing import Optional
import time

from agents.base_agent import Agent, AgentMessage
from vm.executor import Executor, VMError


@dataclass
class ExecutionRecord:
    agent_name: str
    task: str
    raw_llm_output: Optional[str]
    program: Optional[list]
    result: dict
    cycles: int
    max_stack_depth: int
    fault: Optional[object]
    warnings: list[str]
    timestamp: float = field(default_factory=time.time)
    duration_ms: float = 0.0


class SwarmError(Exception):
    pass


class Swarm:
    MAX_AGENT_HOPS = 10

    def __init__(self) -> None:
        self.agents: dict[str, Agent] = {}
        self.execution_log: list[ExecutionRecord] = []

    def register(self, agent: Agent) -> None:
        if agent.name in self.agents:
            raise SwarmError(f"Agent '{agent.name}' is already registered")
        self.agents[agent.name] = agent

    def get_agent(self, name: str) -> Agent:
        if name not in self.agents:
            raise SwarmError(f"Agent '{name}' not found in swarm")
        return self.agents[name]

    def dispatch(
        self,
        agent_name: str,
        task: str,
        initial_memory: Optional[dict] = None,
        program: Optional[list] = None,
        hop_count: int = 0,
    ) -> dict:
        """
        Dispatch a task to a named agent.

        If program is provided directly (for testing), skip transpilation.
        If program is None and agent has a transpiler, transpile the task first.
        Returns the final execution result dict.
        """
        if hop_count > self.MAX_AGENT_HOPS:
            raise SwarmError(
                f"Max agent hops ({self.MAX_AGENT_HOPS}) exceeded. "
                "Possible cycle in YIELD_TO chain."
            )

        agent = self.get_agent(agent_name)

        if initial_memory:
            agent.load_memory(initial_memory)

        raw_llm_output = None
        fault = None
        warnings: list[str] = []

        if program is None:
            if not agent.has_transpiler():
                raise SwarmError(
                    f"Agent '{agent_name}' has no transpiler and no program was provided"
                )
            transpile_result = agent.transpiler.transpile(
                task,
                agent.memory.snapshot(),
                list(agent.tools.keys()),
            )
            program = transpile_result["program"]
            raw_llm_output = transpile_result["raw_output"]
            fault = transpile_result["fault"]
            warnings = transpile_result["warnings"]

            if program is None:
                record = ExecutionRecord(
                    agent_name=agent_name,
                    task=task,
                    raw_llm_output=raw_llm_output,
                    program=None,
                    result={"status": "fault", "error": "Transpilation failed"},
                    cycles=0,
                    max_stack_depth=0,
                    fault=fault,
                    warnings=warnings,
                )
                self.execution_log.append(record)
                return record.result

        executor = Executor(program, agent.memory, agent.tools)
        start = time.perf_counter()

        try:
            result = executor.run()
        except VMError as exc:
            result = {"status": "fault", "error": str(exc)}
        except Exception as exc:
            result = {"status": "fault", "error": f"Unexpected error: {str(exc)}"}

        duration_ms = (time.perf_counter() - start) * 1000

        record = ExecutionRecord(
            agent_name=agent_name,
            task=task,
            raw_llm_output=raw_llm_output,
            program=program,
            result=result,
            cycles=executor.cycles,
            max_stack_depth=executor.max_stack_depth,
            fault=fault,
            warnings=warnings,
            duration_ms=duration_ms,
        )
        self.execution_log.append(record)

        if result.get("status") == "yield":
            target = result["target_agent"]
            msg = AgentMessage(
                sender=agent_name,
                recipient=target,
                stack_snapshot=result["stack"],
                task=f"[routed from {agent_name}] {task}",
            )
            target_agent = self.get_agent(target)
            target_agent.inbox.append(msg)
            return self.dispatch(target, msg.task, hop_count=hop_count + 1)

        return result

    def get_log(self, agent_name: Optional[str] = None) -> list[ExecutionRecord]:
        if agent_name:
            return [record for record in self.execution_log if record.agent_name == agent_name]
        return self.execution_log

    def summary(self) -> dict:
        total = len(self.execution_log)
        faults = sum(1 for record in self.execution_log if record.result.get("status") == "fault")
        yields = sum(1 for record in self.execution_log if record.result.get("status") == "yield")
        halts = sum(1 for record in self.execution_log if record.result.get("status") == "halt")
        avg_cycles = sum(record.cycles for record in self.execution_log) / max(total, 1)
        return {
            "total_dispatches": total,
            "halt": halts,
            "fault": faults,
            "yield": yields,
            "avg_cycles": round(avg_cycles, 2),
        }
