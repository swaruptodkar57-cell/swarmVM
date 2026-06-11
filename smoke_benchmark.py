"""Smoke test: hand-crafted perfect programs for all easy puzzles."""

import sys

from benchmarks.metrics import PuzzleScore
from benchmarks.report import print_puzzle_breakdown, print_summary_table
from benchmarks.runner import load_all_puzzles, run_puzzle_with_program
from vm.opcodes import Op

MODEL = "hand_crafted"

EASY_PROGRAMS: dict[str, list[tuple]] = {
    "add_two_numbers": [
        (Op.PUSH_MEM, "0"),
        (Op.PUSH_MEM, "1"),
        (Op.ADD,),
        (Op.HALT,),
    ],
    "multiply_two_numbers": [
        (Op.PUSH_MEM, "0"),
        (Op.PUSH_MEM, "1"),
        (Op.MUL,),
        (Op.HALT,),
    ],
    "subtract_numbers": [
        (Op.PUSH_MEM, "0"),
        (Op.PUSH_MEM, "1"),
        (Op.SUB,),
        (Op.HALT,),
    ],
    "push_literal": [
        (Op.PUSH, 255),
        (Op.HALT,),
    ],
    "memory_roundtrip": [
        (Op.PUSH, 99),
        (Op.STORE, "temp"),
        (Op.PUSH_MEM, "temp"),
        (Op.HALT,),
    ],
    "double_value": [
        (Op.PUSH_MEM, "x"),
        (Op.DUP,),
        (Op.ADD,),
        (Op.HALT,),
    ],
    "compare_equal": [
        (Op.PUSH_MEM, "0"),
        (Op.PUSH_MEM, "1"),
        (Op.EQ,),
        (Op.HALT,),
    ],
    "compare_not_equal": [
        (Op.PUSH_MEM, "0"),
        (Op.PUSH_MEM, "1"),
        (Op.EQ,),
        (Op.HALT,),
    ],
}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    all_puzzles = load_all_puzzles()
    easy_puzzles = [puzzle for puzzle in all_puzzles if puzzle["difficulty"] == "easy"]
    assert len(easy_puzzles) == 8, f"Expected 8 easy puzzles, got {len(easy_puzzles)}"

    scores: list[PuzzleScore] = []

    print(f"Running {len(easy_puzzles)} easy puzzles with model '{MODEL}'...\n")

    for puzzle in easy_puzzles:
        puzzle_id = puzzle["id"]
        program = EASY_PROGRAMS[puzzle_id]
        score = run_puzzle_with_program(puzzle, program, MODEL, {})
        scores.append(score)

        icon = "✓" if score.correct else ("⚡" if score.faulted else "✗")
        print(
            f"  {icon} {puzzle_id}: result={score.result_value!r}, "
            f"expected={score.expected_value!r}, cycles={score.cycles}"
        )
        assert score.correct is True, (
            f"Puzzle {puzzle_id} failed: got {score.result_value!r}, "
            f"expected {score.expected_value!r}"
        )

    print_summary_table(scores, [MODEL])
    print_puzzle_breakdown(scores)
    print("\nPhase 4 complete. Benchmarking suite is ready for live LLM runs.")


if __name__ == "__main__":
    main()
