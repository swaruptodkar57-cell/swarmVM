"""Tests for SwarmVM core."""

import pytest

from vm.executor import Executor, VMError
from vm.memory import AgentMemory
from vm.opcodes import Op
from vm.stack import Stack, StackUnderflowError


@pytest.fixture
def memory() -> AgentMemory:
    return AgentMemory()


@pytest.fixture
def tools() -> dict[str, object]:
    return {"double": lambda x: x * 2}


def run_program(
    program: list[tuple],
    memory: AgentMemory | None = None,
    tools: dict[str, object] | None = None,
) -> dict:
    executor = Executor(program, memory or AgentMemory(), tools or {})
    return executor.run()


def test_push_halt(memory: AgentMemory) -> None:
    executor = Executor([(Op.PUSH, 42), (Op.HALT,)], memory, {})
    result = executor.run()
    assert result["result"] == 42
    assert result["status"] == "halt"


def test_addition(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 5), (Op.PUSH, 3), (Op.ADD,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 8


def test_subtraction(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 10), (Op.PUSH, 4), (Op.SUB,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 6


def test_multiplication(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 6), (Op.PUSH, 7), (Op.MUL,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 42


def test_division(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 10), (Op.PUSH, 2), (Op.DIV,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 5.0


def test_division_by_zero(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 1), (Op.PUSH, 0), (Op.DIV,)]
    executor = Executor(program, memory, {})
    with pytest.raises(VMError):
        executor.run()


def test_stack_underflow() -> None:
    stack = Stack()
    with pytest.raises(StackUnderflowError):
        stack.pop()


def test_dup(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 5), (Op.DUP,), (Op.ADD,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 10


def test_swap(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 3), (Op.PUSH, 7), (Op.SWAP,), (Op.SUB,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 4


def test_eq_true(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 5), (Op.PUSH, 5), (Op.EQ,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 1


def test_eq_false(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 5), (Op.PUSH, 3), (Op.EQ,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 0


def test_lt(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 3), (Op.PUSH, 5), (Op.LT,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 1


def test_gt(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 7), (Op.PUSH, 2), (Op.GT,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 1


def test_jmp(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 99), (Op.JMP, 3), (Op.PUSH, 0), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 99


def test_jz_taken(memory: AgentMemory) -> None:
    # Sentinel PUSH keeps a value on stack after JZ pops the condition.
    program = [(Op.PUSH, 42), (Op.PUSH, 0), (Op.JZ, 4), (Op.PUSH, 99), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["status"] == "halt"
    assert result["result"] != 99


def test_jnz_taken(memory: AgentMemory) -> None:
    # Sentinel PUSH keeps a value on stack after JNZ pops the condition.
    program = [(Op.PUSH, 42), (Op.PUSH, 1), (Op.JNZ, 4), (Op.PUSH, 0), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["status"] == "halt"
    assert result["result"] != 0


def test_memory_store_load(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 42), (Op.STORE, "x"), (Op.PUSH_MEM, "x"), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 42


def test_call_tool(memory: AgentMemory, tools: dict[str, object]) -> None:
    program = [(Op.PUSH, 5), (Op.CALL_TOOL, "double"), (Op.HALT,)]
    result = run_program(program, memory, tools)
    assert result["result"] == 10


def test_call_unknown_tool(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 5), (Op.CALL_TOOL, "nonexistent")]
    executor = Executor(program, memory, {})
    with pytest.raises(VMError):
        executor.run()


def test_yield_to(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 1), (Op.YIELD_TO, "agent_b")]
    executor = Executor(program, memory, {})
    result = executor.run()
    assert result["status"] == "yield"
    assert result["target_agent"] == "agent_b"


def test_fail(memory: AgentMemory) -> None:
    program = [(Op.FAIL, "test error")]
    executor = Executor(program, memory, {})
    with pytest.raises(VMError):
        executor.run()


def test_cycles_counted(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 1), (Op.PUSH, 2), (Op.ADD,), (Op.HALT,)]
    executor = Executor(program, memory, {})
    executor.run()
    assert executor.cycles == 4


def test_max_stack_depth(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 1), (Op.PUSH, 2), (Op.PUSH, 3), (Op.ADD,), (Op.HALT,)]
    executor = Executor(program, memory, {})
    executor.run()
    assert executor.max_stack_depth == 3


def test_not(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 0), (Op.NOT,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 1


def test_and(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 1), (Op.PUSH, 0), (Op.AND,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 0


def test_or(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 0), (Op.PUSH, 1), (Op.OR,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 1


def test_mod_operator(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 17), (Op.PUSH, 5), (Op.MOD,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 2


def test_chained_ops(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 2), (Op.PUSH, 3), (Op.MUL,), (Op.PUSH, 4), (Op.ADD,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 10


def test_dup_and_mul(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 7), (Op.DUP,), (Op.MUL,), (Op.HALT,)]
    result = run_program(program, memory)
    assert result["result"] == 49


def test_nested_memory(memory: AgentMemory) -> None:
    program = [
        (Op.PUSH, 10),
        (Op.STORE, "a"),
        (Op.PUSH_MEM, "a"),
        (Op.PUSH, 5),
        (Op.ADD,),
        (Op.STORE, "b"),
        (Op.PUSH_MEM, "b"),
        (Op.HALT,),
    ]
    result = run_program(program, memory)
    assert result["result"] == 15


def test_program_without_halt_raises(memory: AgentMemory) -> None:
    program = [(Op.PUSH, 1), (Op.PUSH, 2), (Op.ADD,)]
    executor = Executor(program, memory, {})
    with pytest.raises(VMError, match="without HALT"):
        executor.run()
