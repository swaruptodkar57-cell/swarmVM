"""Manual sanity checks for SwarmVM Phase 2 transpiler."""

from transpiler.parser import AssemblyParser, ParseError
from vm.executor import Executor, VMError
from vm.memory import AgentMemory


PROGRAMS: list[dict] = [
    {
        "name": "memory_add",
        "raw": "PUSH_MEM 0\nPUSH_MEM 1\nADD\nHALT",
        "memory": {0: 10, 1: 32},
        "tools": {},
        "expect_parse": True,
    },
    {
        "name": "tool_call",
        "raw": 'PUSH "AAPL"\nCALL_TOOL "web_search"\nHALT',
        "memory": {},
        "tools": {"web_search": lambda q: f"price: 42 for {q}"},
        "expect_parse": True,
    },
    {
        "name": "zero_arg_ops",
        "raw": "PUSH 0\nNOT\nDUP\nADD\nHALT",
        "memory": {},
        "tools": {},
        "expect_parse": True,
    },
    {
        "name": "invalid_opcode",
        "raw": "PUSH 5\nFOO_OP 3\nHALT",
        "memory": {},
        "tools": {},
        "expect_parse": False,
    },
    {
        "name": "missing_halt",
        "raw": "PUSH 5\nPUSH 3\nADD",
        "memory": {},
        "tools": {},
        "expect_parse": True,
    },
]


def summarize_program(raw: str) -> str:
    first = raw.splitlines()[0].strip()
    line_count = len([line for line in raw.splitlines() if line.strip()])
    return f"{first} ... ({line_count} lines)"


def run_case(parser: AssemblyParser, case: dict) -> tuple[str, str, str, str]:
    program_label = summarize_program(case["raw"])

    try:
        program = parser.parse(case["raw"])
    except ParseError as exc:
        valid = "no"
        warnings = "-"
        result = f"ParseError: {exc}"
        return program_label, valid, warnings, result

    warnings_list = parser.validate(program)
    warnings = "; ".join(warnings_list) if warnings_list else "-"
    valid = "yes" if not warnings_list else "warn"

    if not any(
        instruction[0].name in ("HALT", "FAIL") for instruction in program
    ):
        result = "skipped (no HALT/FAIL)"
        return program_label, valid, warnings, result

    memory = AgentMemory()
    memory.load(case["memory"])
    executor = Executor(program, memory, case["tools"])

    try:
        outcome = executor.run()
        result = str(outcome["result"])
    except (VMError, Exception) as exc:
        result = f"RuntimeError: {exc}"

    return program_label, valid, warnings, result


def main() -> None:
    parser = AssemblyParser()

    headers = ("program", "valid?", "warnings", "result")
    rows = [run_case(parser, case) for case in PROGRAMS]

    col_widths = [
        max(len(headers[i]), max(len(row[i]) for row in rows))
        for i in range(len(headers))
    ]

    def fmt_row(cells: tuple[str, ...]) -> str:
        return " | ".join(cell.ljust(col_widths[i]) for i, cell in enumerate(cells))

    print(fmt_row(headers))
    print("-+-".join("-" * width for width in col_widths))
    for row in rows:
        print(fmt_row(row))


if __name__ == "__main__":
    main()
