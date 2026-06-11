"""Tests for SwarmVM benchmarking suite."""

import csv as csv_lib

from pathlib import Path

from benchmarks.metrics import (
    PuzzleScore,
    aggregate_model_stats,
    logic_density,
)
from benchmarks.runner import _write_csv, load_all_puzzles, run_puzzle_with_program
from vm.opcodes import Op


def test_load_puzzles_returns_22() -> None:
    puzzles = load_all_puzzles()
    assert len(puzzles) == 22


def test_all_puzzles_have_required_fields() -> None:
    puzzles = load_all_puzzles()
    required = [
        "id",
        "difficulty",
        "task",
        "memory",
        "expected_result",
        "optimal_instruction_count",
    ]
    for puzzle in puzzles:
        for field in required:
            assert field in puzzle, f"Puzzle {puzzle.get('id', '?')} missing field '{field}'"


def test_no_duplicate_puzzle_ids() -> None:
    puzzles = load_all_puzzles()
    ids = [puzzle["id"] for puzzle in puzzles]
    assert len(ids) == len(set(ids)), "Duplicate puzzle IDs found"


def test_logic_density_basic() -> None:
    ld = logic_density("add two numbers from memory", 4)
    assert ld > 0
    assert isinstance(ld, float)


def test_logic_density_zero_instructions() -> None:
    ld = logic_density("some task", 0)
    assert ld == 0.0


def test_logic_density_more_instructions_lower_score() -> None:
    ld_efficient = logic_density("multiply two numbers", 4)
    ld_bloated = logic_density("multiply two numbers", 20)
    assert ld_efficient > ld_bloated


def test_run_puzzle_add_two_numbers() -> None:
    puzzle = {
        "id": "add_two_numbers",
        "difficulty": "easy",
        "task": "Add memory[0] and memory[1]",
        "memory": {"0": 14, "1": 27},
        "expected_result": 41,
        "expected_result_type": "int",
        "optimal_instruction_count": 4,
    }
    program = [(Op.PUSH_MEM, "0"), (Op.PUSH_MEM, "1"), (Op.ADD,), (Op.HALT,)]
    score = run_puzzle_with_program(puzzle, program, "test_model", {})
    assert score.correct is True
    assert score.result_value == 41
    assert score.cycles == 4


def test_run_puzzle_wrong_result() -> None:
    puzzle = {
        "id": "test",
        "difficulty": "easy",
        "task": "Return 5",
        "memory": {},
        "expected_result": 5,
        "expected_result_type": "int",
        "optimal_instruction_count": 2,
    }
    program = [(Op.PUSH, 99), (Op.HALT,)]
    score = run_puzzle_with_program(puzzle, program, "test_model", {})
    assert score.correct is False
    assert score.result_value == 99


def test_run_puzzle_fault() -> None:
    puzzle = {
        "id": "test",
        "difficulty": "easy",
        "task": "Return 5",
        "memory": {},
        "expected_result": 5,
        "expected_result_type": "int",
        "optimal_instruction_count": 2,
    }
    program = [(Op.FAIL, "deliberate")]
    score = run_puzzle_with_program(puzzle, program, "test_model", {})
    assert score.faulted is True
    assert score.correct is False


def test_efficiency_ratio_perfect() -> None:
    puzzle = {
        "id": "t",
        "difficulty": "easy",
        "task": "t",
        "memory": {},
        "expected_result": 1,
        "expected_result_type": "int",
        "optimal_instruction_count": 4,
    }
    program = [(Op.PUSH, 1), (Op.HALT,)]
    score = run_puzzle_with_program(puzzle, program, "m", {})
    assert score.efficiency_ratio == 2.0


def test_aggregate_stats() -> None:
    scores = [
        PuzzleScore(
            "p1", "m1", "easy", True, 1, 1, 4, 2, 1.0, 2.5, False, None, None, 10.0, []
        ),
        PuzzleScore(
            "p2", "m1", "easy", False, 0, 1, 8, 3, 0.5, 1.5, False, None, None, 15.0, []
        ),
        PuzzleScore(
            "p3", "m1", "easy", True, 1, 1, 4, 2, 1.0, 2.5, False, None, None, 10.0, []
        ),
    ]
    stats = aggregate_model_stats(scores, "m1")
    assert stats["accuracy"] == round(2 / 3, 3)
    assert stats["total_puzzles"] == 3


def test_csv_output(tmp_path: Path) -> None:
    puzzle = {
        "id": "csv_test",
        "difficulty": "easy",
        "task": "push 1",
        "memory": {},
        "expected_result": 1,
        "expected_result_type": "int",
        "optimal_instruction_count": 2,
    }
    program = [(Op.PUSH, 1), (Op.HALT,)]
    score = run_puzzle_with_program(puzzle, program, "test_model", {})
    csv_file = str(tmp_path / "test_results.csv")
    _write_csv([score], csv_file)

    with open(csv_file, encoding="utf-8") as handle:
        rows = list(csv_lib.DictReader(handle))

    assert len(rows) == 1
    assert rows[0]["puzzle_id"] == "csv_test"
    assert rows[0]["correct"] == "True"
