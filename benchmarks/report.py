"""Generate summary tables from benchmark results."""

import csv

from benchmarks.metrics import PuzzleScore, aggregate_model_stats


def load_scores_from_csv(csv_path: str) -> list[dict]:
    """Load benchmark score rows from a CSV file."""
    with open(csv_path, encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def print_summary_table(scores: list[PuzzleScore], models: list[str]) -> None:
    """Print a formatted markdown table of model performance."""
    print("\n## SwarmVM Benchmark Results\n")
    header = (
        "| Model | Accuracy | Avg Cycles | Avg Logic Density | "
        "Avg Efficiency | Fault Rate |"
    )
    print(header)
    print("|-------|----------|------------|-------------------|----------------|------------|")

    for model in models:
        stats = aggregate_model_stats(scores, model)
        if stats:
            print(
                f"| {stats['model']} | {stats['accuracy']:.1%} | "
                f"{stats['avg_cycles']:.1f} | {stats['avg_logic_density']:.4f} | "
                f"{stats['avg_efficiency_ratio']:.3f} | {stats['fault_rate']:.1%} |"
            )


def print_puzzle_breakdown(scores: list[PuzzleScore]) -> None:
    """Print per-puzzle results for all models."""
    puzzle_ids = sorted({score.puzzle_id for score in scores})
    models = sorted({score.model for score in scores})

    print("\n## Per-Puzzle Results\n")
    header = "| Puzzle | Difficulty | " + " | ".join(models) + " |"
    print(header)
    print("|--------|------------|" + "|".join(["-------"] * len(models)) + "|")

    for puzzle_id in puzzle_ids:
        puzzle_scores = {score.model: score for score in scores if score.puzzle_id == puzzle_id}
        difficulty = next(
            (score.difficulty for score in scores if score.puzzle_id == puzzle_id),
            "?",
        )
        cells = []
        for model in models:
            score = puzzle_scores.get(model)
            if score:
                cells.append("✓" if score.correct else ("⚡" if score.faulted else "✗"))
            else:
                cells.append("–")
        print(f"| {puzzle_id} | {difficulty} | " + " | ".join(cells) + " |")
