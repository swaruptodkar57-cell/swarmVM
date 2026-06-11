"""
SwarmVM Live Benchmark Runner

Usage examples:
  python run_benchmarks.py
  python run_benchmarks.py --models gpt-4o-mini,claude-haiku-4-5-20251001
  python run_benchmarks.py --models gpt-4o --difficulty easy
  python run_benchmarks.py --models gpt-4o-mini,gpt-4o,claude-sonnet-4-6,claude-haiku-4-5-20251001 --output results.csv
"""

import argparse
import os
import sys

from dotenv import load_dotenv

load_dotenv()

from benchmarks.report import print_puzzle_breakdown, print_summary_table
from benchmarks.runner import load_all_puzzles, run_benchmark
from transpiler.llm_client import LLMTranspiler

DEFAULT_MODELS = [
    "gpt-4o-mini",
    "claude-haiku-4-5-20251001",
]

ALL_MODELS = [
    "gpt-4o",
    "gpt-4o-mini",
    "claude-sonnet-4-6",
    "claude-haiku-4-5-20251001",
]


def build_transpiler_factory(models: list[str]):
    """Return a factory that creates one LLMTranspiler per model."""

    def factory():
        transpilers = {}
        for model in models:
            transpilers[model] = LLMTranspiler(model=model)
        return transpilers

    return factory


def validate_env(models: list[str]) -> None:
    """Check required API keys are present before starting a benchmark run."""
    needs_openai = any(
        not model.startswith("claude-") and not model.startswith("ollama/")
        for model in models
    )
    needs_anthropic = any(model.startswith("claude-") for model in models)

    missing = []
    if needs_openai and not os.environ.get("OPENAI_API_KEY"):
        missing.append("OPENAI_API_KEY")
    if needs_anthropic and not os.environ.get("ANTHROPIC_API_KEY"):
        missing.append("ANTHROPIC_API_KEY")

    if missing:
        print("\n[ERROR] Missing API keys in your .env file:")
        for key in missing:
            print(f"  {key} is not set")
        print("\nAdd them to swarmvm/.env like this:")
        print("  OPENAI_API_KEY=sk-...")
        print("  ANTHROPIC_API_KEY=sk-ant-...")
        sys.exit(1)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(
        description="SwarmVM Benchmark Runner — compare LLMs as compilers"
    )
    cli.add_argument(
        "--models",
        default=",".join(DEFAULT_MODELS),
        help=f"Comma-separated model names. Default: {','.join(DEFAULT_MODELS)}",
    )
    cli.add_argument(
        "--difficulty",
        default="all",
        choices=["easy", "medium", "hard", "all"],
        help="Which puzzle difficulty to run. Default: all",
    )
    cli.add_argument(
        "--output",
        default="benchmark_results.csv",
        help="Output CSV filename. Default: benchmark_results.csv",
    )
    cli.add_argument(
        "--list-models",
        action="store_true",
        help="Print the suggested model list and exit",
    )
    args = cli.parse_args()

    if args.list_models:
        print("Suggested models:")
        for model in ALL_MODELS:
            print(f"  {model}")
        sys.exit(0)

    models = [model.strip() for model in args.models.split(",") if model.strip()]
    validate_env(models)

    all_puzzles = load_all_puzzles()
    if args.difficulty != "all":
        puzzle_ids = [
            puzzle["id"] for puzzle in all_puzzles if puzzle["difficulty"] == args.difficulty
        ]
    else:
        puzzle_ids = None

    puzzle_count = len(puzzle_ids) if puzzle_ids else len(all_puzzles)
    total_calls = puzzle_count * len(models)

    print("\nSwarmVM Benchmark Runner")
    print(f"{'=' * 40}")
    print(f"Models:     {', '.join(models)}")
    print(f"Difficulty: {args.difficulty}")
    print(f"Puzzles:    {puzzle_count}")
    print(f"Total API calls: ~{total_calls}")
    print(f"Output:     {args.output}")
    print(f"{'=' * 40}\n")

    factory = build_transpiler_factory(models)
    scores = run_benchmark(factory, output_csv=args.output, puzzle_filter=puzzle_ids)

    print_summary_table(scores, models)
    print_puzzle_breakdown(scores)
    print(f"\nFull results saved to: {args.output}")
