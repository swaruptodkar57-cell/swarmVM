"""Benchmark runner for SwarmVM."""

import csv
import dataclasses
import json
import time
from pathlib import Path
from typing import Optional

from benchmarks.metrics import PuzzleScore, score_run
from vm.executor import Executor
from vm.memory import AgentMemory

_BASE_DIR = Path(__file__).parent
PUZZLE_FILES = [
    _BASE_DIR / "puzzles" / "easy.json",
    _BASE_DIR / "puzzles" / "medium.json",
    _BASE_DIR / "puzzles" / "hard.json",
]


def load_all_puzzles() -> list[dict]:
    """Load all puzzle definitions from JSON files."""
    puzzles: list[dict] = []
    for path in PUZZLE_FILES:
        if path.exists():
            puzzles.extend(json.loads(path.read_text()))
    return puzzles


def run_puzzle_with_program(
    puzzle: dict,
    program: list,
    model: str,
    tools: dict,
    raw_output: Optional[str] = None,
) -> PuzzleScore:
    """Run a single puzzle with a pre-compiled program."""
    mem = AgentMemory()
    mem.load(puzzle.get("memory", {}))
    executor = Executor(program, mem, tools)
    start = time.perf_counter()

    try:
        result = executor.run()
    except Exception as exc:
        result = {"status": "fault", "error": str(exc)}

    duration_ms = (time.perf_counter() - start) * 1000
    return score_run(
        puzzle=puzzle,
        vm_result=result,
        cycles=executor.cycles,
        max_stack_depth=executor.max_stack_depth,
        model=model,
        raw_output=raw_output,
        duration_ms=duration_ms,
        warnings=[],
    )


def run_benchmark(
    transpiler_factory,
    output_csv: str = "benchmark_results.csv",
    puzzle_filter: Optional[list[str]] = None,
) -> list[PuzzleScore]:
    """
    Run all puzzles against all models provided by transpiler_factory.

    transpiler_factory: callable(model_name: str) -> transpiler instance with .transpile() method
    puzzle_filter: optional list of puzzle IDs to run (runs all if None)
    """
    puzzles = load_all_puzzles()
    if puzzle_filter:
        puzzles = [puzzle for puzzle in puzzles if puzzle["id"] in puzzle_filter]

    all_scores: list[PuzzleScore] = []

    for puzzle in puzzles:
        mock_tools = {
            tool_name: (lambda x, name=tool_name: f"mock_result_for_{x}")
            for tool_name in puzzle.get("tools", [])
        }
        print(f"\n--- Puzzle: {puzzle['id']} ({puzzle['difficulty']}) ---")

        for model_name, transpiler in transpiler_factory().items():
            try:
                transpile_result = transpiler.transpile(
                    puzzle["task"],
                    puzzle.get("memory", {}),
                    list(mock_tools.keys()),
                )
                program = transpile_result.get("program")
                raw_output = transpile_result.get("raw_output", "")

                if program is None:
                    score = PuzzleScore(
                        puzzle_id=puzzle["id"],
                        model=model_name,
                        difficulty=puzzle.get("difficulty", "unknown"),
                        correct=False,
                        result_value=None,
                        expected_value=puzzle.get("expected_result"),
                        cycles=0,
                        max_stack_depth=0,
                        efficiency_ratio=0.0,
                        logic_density=0.0,
                        faulted=True,
                        fault_reason="Transpilation returned None program",
                        raw_llm_output=raw_output,
                        duration_ms=0.0,
                        warnings=[],
                    )
                else:
                    score = run_puzzle_with_program(
                        puzzle,
                        program,
                        model_name,
                        mock_tools,
                        raw_output,
                    )
            except Exception as exc:
                score = PuzzleScore(
                    puzzle_id=puzzle["id"],
                    model=model_name,
                    difficulty=puzzle.get("difficulty", "unknown"),
                    correct=False,
                    result_value=None,
                    expected_value=puzzle.get("expected_result"),
                    cycles=0,
                    max_stack_depth=0,
                    efficiency_ratio=0.0,
                    logic_density=0.0,
                    faulted=True,
                    fault_reason=str(exc),
                    raw_llm_output=None,
                    duration_ms=0.0,
                    warnings=[],
                )

            all_scores.append(score)
            status_icon = "✓" if score.correct else ("⚡" if score.faulted else "✗")
            print(
                f"  [{model_name}] {status_icon} "
                f"cycles={score.cycles} ld={score.logic_density}"
            )

    _write_csv(all_scores, output_csv)
    print(f"\nResults written to {output_csv}")
    return all_scores


def _write_csv(scores: list[PuzzleScore], output_path: str) -> None:
    if not scores:
        return

    rows = [dataclasses.asdict(score) for score in scores]
    with open(output_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
