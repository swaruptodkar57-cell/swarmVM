"""Benchmark metrics for SwarmVM."""

import math
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class PuzzleScore:
    puzzle_id: str
    model: str
    difficulty: str
    correct: bool
    result_value: Any
    expected_value: Any
    cycles: int
    max_stack_depth: int
    efficiency_ratio: float
    logic_density: float
    faulted: bool
    fault_reason: Optional[str]
    raw_llm_output: Optional[str]
    duration_ms: float
    warnings: list[str]


def logic_density(task_description: str, instruction_count: int) -> float:
    """
    Logic Density = task_token_count / log(instruction_count + 1)

    Measures semantic complexity per unit of bytecode.
    Higher = more efficient mapping from task to program.
    A model that uses 4 instructions to express a 20-word task
    scores higher than one using 12 instructions for the same task.
    """
    token_count = len(task_description.split())
    if instruction_count == 0:
        return 0.0
    return round(token_count / math.log(instruction_count + 1), 4)


def check_result(result_value: Any, expected_result: Any, expected_type: str) -> bool:
    """
    Check if a VM result matches the puzzle expected output.

    expected_type: "int", "float", "str", "any" (type check only), or null maps to "any"
    """
    if expected_type == "any" or expected_result is None:
        return result_value is not None

    if expected_result is not None:
        return result_value == expected_result

    type_map = {"int": int, "float": float, "str": str}
    if expected_type in type_map:
        return isinstance(result_value, type_map[expected_type])

    return False


def score_run(
    puzzle: dict,
    vm_result: dict,
    cycles: int,
    max_stack_depth: int,
    model: str,
    raw_output: Optional[str],
    duration_ms: float,
    warnings: list[str],
) -> PuzzleScore:
    """Compute a full PuzzleScore from a completed VM run."""
    faulted = vm_result.get("status") == "fault"
    result_value = vm_result.get("result") if not faulted else None
    expected = puzzle.get("expected_result")
    expected_type = puzzle.get("expected_result_type", "any")
    correct = (not faulted) and check_result(result_value, expected, expected_type)
    efficiency_ratio = round(puzzle.get("optimal_instruction_count", 1) / max(cycles, 1), 3)
    ld = logic_density(puzzle["task"], cycles)

    return PuzzleScore(
        puzzle_id=puzzle["id"],
        model=model,
        difficulty=puzzle.get("difficulty", "unknown"),
        correct=correct,
        result_value=result_value,
        expected_value=expected,
        cycles=cycles,
        max_stack_depth=max_stack_depth,
        efficiency_ratio=efficiency_ratio,
        logic_density=ld,
        faulted=faulted,
        fault_reason=vm_result.get("error") if faulted else None,
        raw_llm_output=raw_output,
        duration_ms=duration_ms,
        warnings=warnings,
    )


def aggregate_model_stats(scores: list[PuzzleScore], model: str) -> dict:
    """Compute aggregate stats for a single model across all puzzles."""
    model_scores = [score for score in scores if score.model == model]
    if not model_scores:
        return {}

    total = len(model_scores)
    correct = sum(1 for score in model_scores if score.correct)
    faulted = sum(1 for score in model_scores if score.faulted)

    return {
        "model": model,
        "total_puzzles": total,
        "correct": correct,
        "accuracy": round(correct / total, 3),
        "fault_rate": round(faulted / total, 3),
        "avg_cycles": round(sum(score.cycles for score in model_scores) / total, 2),
        "avg_logic_density": round(
            sum(score.logic_density for score in model_scores) / total, 4
        ),
        "avg_efficiency_ratio": round(
            sum(score.efficiency_ratio for score in model_scores) / total, 3
        ),
        "avg_duration_ms": round(
            sum(score.duration_ms for score in model_scores) / total, 2
        ),
    }
