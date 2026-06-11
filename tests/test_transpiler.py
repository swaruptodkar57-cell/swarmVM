"""Tests for SwarmVM transpilation pipeline."""

import pytest

from transpiler.faults import FaultReport, FaultType
from transpiler.parser import AssemblyParser, ParseError
from transpiler.prompt import build_prompt
from vm.executor import Executor
from vm.memory import AgentMemory
from vm.opcodes import Op


@pytest.fixture
def parser() -> AssemblyParser:
    return AssemblyParser()


def test_parse_simple_addition(parser: AssemblyParser) -> None:
    raw = "PUSH 5\nPUSH 3\nADD\nHALT"
    program = parser.parse(raw)
    assert program == [(Op.PUSH, 5), (Op.PUSH, 3), (Op.ADD,), (Op.HALT,)]


def test_parse_string_args(parser: AssemblyParser) -> None:
    raw = 'PUSH "hello"\nCALL_TOOL "web_search"\nHALT'
    program = parser.parse(raw)
    assert program[0] == (Op.PUSH, "hello")
    assert program[1] == (Op.CALL_TOOL, "web_search")


def test_parse_memory_ops(parser: AssemblyParser) -> None:
    raw = "PUSH_MEM 0\nPUSH_MEM 1\nADD\nSTORE 2\nHALT"
    program = parser.parse(raw)
    assert program[0] == (Op.PUSH_MEM, 0)
    assert program[3] == (Op.STORE, 2)


def test_parse_jump_instructions(parser: AssemblyParser) -> None:
    raw = "PUSH 0\nJZ 3\nPUSH 1\nHALT"
    program = parser.parse(raw)
    assert program[1] == (Op.JZ, 3)


def test_parse_invalid_opcode_raises(parser: AssemblyParser) -> None:
    raw = "PUSH 5\nFOO_OP 3\nHALT"
    with pytest.raises(ParseError) as exc_info:
        parser.parse(raw)
    assert "FOO_OP" in str(exc_info.value)


def test_parse_skips_empty_lines(parser: AssemblyParser) -> None:
    raw = "PUSH 5\n\n\nPUSH 3\nADD\nHALT"
    program = parser.parse(raw)
    assert len(program) == 4


def test_validate_missing_halt(parser: AssemblyParser) -> None:
    raw = "PUSH 5\nPUSH 3\nADD"
    program = parser.parse(raw)
    warnings = parser.validate(program)
    assert any("HALT" in w for w in warnings)


def test_validate_jump_oob(parser: AssemblyParser) -> None:
    raw = "PUSH 1\nJMP 99\nHALT"
    program = parser.parse(raw)
    warnings = parser.validate(program)
    assert any("out of bounds" in w for w in warnings)


def test_validate_clean_program(parser: AssemblyParser) -> None:
    raw = "PUSH 5\nPUSH 3\nADD\nHALT"
    program = parser.parse(raw)
    warnings = parser.validate(program)
    assert len(warnings) == 0


def test_build_prompt_contains_task() -> None:
    prompt = build_prompt("add two numbers", {"0": 5, "1": 3}, ["web_search"])
    assert "add two numbers" in prompt
    assert "web_search" in prompt


def test_parse_then_execute_addition(parser: AssemblyParser) -> None:
    raw = "PUSH_MEM 0\nPUSH_MEM 1\nADD\nHALT"
    program = parser.parse(raw)
    mem = AgentMemory()
    mem.load({0: 14, 1: 27})
    ex = Executor(program, mem, {})
    result = ex.run()
    assert result["result"] == 41


def test_parse_then_execute_conditional(parser: AssemblyParser) -> None:
    raw = "PUSH_MEM 0\nJNZ 4\nPUSH 0\nHALT\nPUSH 1\nHALT"
    program = parser.parse(raw)
    mem = AgentMemory()
    mem.load({0: 1})
    ex = Executor(program, mem, {})
    result = ex.run()
    assert result["result"] == 1


def test_parse_float_literal(parser: AssemblyParser) -> None:
    raw = "PUSH 3.14\nHALT"
    program = parser.parse(raw)
    assert program[0] == (Op.PUSH, 3.14)


def test_parse_yield_to(parser: AssemblyParser) -> None:
    raw = 'YIELD_TO "agent_b"'
    program = parser.parse(raw)
    assert program[0] == (Op.YIELD_TO, "agent_b")


def test_validate_starts_with_halt_warning(parser: AssemblyParser) -> None:
    raw = "HALT"
    program = parser.parse(raw)
    warnings = parser.validate(program)
    assert any("starts with HALT" in warning for warning in warnings)
