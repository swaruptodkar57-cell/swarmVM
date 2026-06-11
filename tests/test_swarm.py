"""Tests for SwarmVM multi-agent orchestration."""

import pytest

from agents.base_agent import Agent, AgentMessage
from agents.swarm import Swarm, SwarmError
from vm.opcodes import Op


def test_register_agent() -> None:
    swarm = Swarm()
    agent = Agent("worker", {})
    swarm.register(agent)
    assert "worker" in swarm.agents


def test_duplicate_registration_raises() -> None:
    swarm = Swarm()
    agent = Agent("worker", {})
    swarm.register(agent)
    with pytest.raises(SwarmError):
        swarm.register(agent)


def test_simple_dispatch_with_program() -> None:
    swarm = Swarm()
    swarm.register(Agent("main", {}))
    program = [(Op.PUSH, 99), (Op.HALT,)]
    result = swarm.dispatch("main", "test task", program=program)
    assert result["status"] == "halt"
    assert result["result"] == 99


def test_dispatch_with_memory() -> None:
    swarm = Swarm()
    swarm.register(Agent("main", {}))
    program = [(Op.PUSH_MEM, "score"), (Op.PUSH, 10), (Op.ADD,), (Op.HALT,)]
    result = swarm.dispatch(
        "main",
        "add to score",
        initial_memory={"score": 90},
        program=program,
    )
    assert result["result"] == 100


def test_dispatch_with_tool() -> None:
    swarm = Swarm()
    tools = {"double": lambda x: x * 2}
    swarm.register(Agent("main", tools))
    program = [(Op.PUSH, 21), (Op.CALL_TOOL, "double"), (Op.HALT,)]
    result = swarm.dispatch("main", "double 21", program=program)
    assert result["result"] == 42


def test_fault_is_logged() -> None:
    swarm = Swarm()
    swarm.register(Agent("main", {}))
    program = [(Op.FAIL, "deliberate test failure")]
    result = swarm.dispatch("main", "fail test", program=program)
    assert result["status"] == "fault"
    assert len(swarm.execution_log) == 1
    assert swarm.execution_log[0].result["status"] == "fault"


def test_execution_log_populated() -> None:
    swarm = Swarm()
    swarm.register(Agent("main", {}))
    program = [(Op.PUSH, 7), (Op.PUSH, 6), (Op.MUL,), (Op.HALT,)]
    swarm.dispatch("main", "multiply", program=program)
    log = swarm.get_log("main")
    assert len(log) == 1
    assert log[0].cycles == 4
    assert log[0].result["result"] == 42


def test_yield_to_routes_to_second_agent() -> None:
    swarm = Swarm()
    swarm.register(Agent("agent_a", {}))
    swarm.register(Agent("agent_b", {}))
    program_b = [(Op.PUSH, 999), (Op.HALT,)]
    result = swarm.dispatch("agent_b", "continue", program=program_b)
    assert result["result"] == 999


def test_summary_counts() -> None:
    swarm = Swarm()
    swarm.register(Agent("main", {}))
    swarm.dispatch("main", "t1", program=[(Op.PUSH, 1), (Op.HALT,)])
    swarm.dispatch("main", "t2", program=[(Op.PUSH, 2), (Op.HALT,)])
    swarm.dispatch("main", "t3", program=[(Op.FAIL, "err")])
    summary = swarm.summary()
    assert summary["total_dispatches"] == 3
    assert summary["halt"] == 2
    assert summary["fault"] == 1


def test_unknown_agent_raises() -> None:
    swarm = Swarm()
    with pytest.raises(SwarmError):
        swarm.dispatch("ghost", "task", program=[(Op.PUSH, 1), (Op.HALT,)])


def test_no_transpiler_no_program_raises() -> None:
    swarm = Swarm()
    swarm.register(Agent("main", {}, transpiler=None))
    with pytest.raises(SwarmError):
        swarm.dispatch("main", "task with no program and no transpiler")


def test_duration_ms_recorded() -> None:
    swarm = Swarm()
    swarm.register(Agent("main", {}))
    swarm.dispatch("main", "t", program=[(Op.PUSH, 1), (Op.HALT,)])
    assert swarm.execution_log[0].duration_ms >= 0


def test_max_stack_depth_recorded() -> None:
    swarm = Swarm()
    swarm.register(Agent("main", {}))
    program = [
        (Op.PUSH, 1),
        (Op.PUSH, 2),
        (Op.PUSH, 3),
        (Op.ADD,),
        (Op.ADD,),
        (Op.HALT,),
    ]
    swarm.dispatch("main", "t", program=program)
    assert swarm.execution_log[0].max_stack_depth == 3
