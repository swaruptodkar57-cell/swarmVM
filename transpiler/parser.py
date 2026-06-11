"""Parse Swarm Assembly text into VM program tuples."""

from vm.opcodes import Op


class ParseError(Exception):
    """Raised when assembly text cannot be parsed."""


class AssemblyParser:
    """Parse LLM-produced assembly into executable programs."""

    def __init__(self) -> None:
        pass

    def parse(self, raw_text: str) -> list[tuple]:
        """Parse assembly text into a list of (Op, *args) instruction tuples."""
        program: list[tuple] = []
        lines = raw_text.splitlines()

        for line_number, line in enumerate(lines):
            stripped = line.strip()
            if not stripped:
                continue

            tokens = stripped.split()
            op_name = tokens[0]

            try:
                op = Op[op_name.upper()]
            except KeyError as exc:
                raise ParseError(
                    f"Unknown opcode '{op_name}' on line {line_number}: '{line}'"
                ) from exc

            args = [self._parse_arg(token) for token in tokens[1:]]
            program.append((op, *args))

        return program

    def _parse_arg(self, arg: str) -> object:
        """Parse a single assembly argument token."""
        if len(arg) >= 2 and arg[0] == '"' and arg[-1] == '"':
            return arg[1:-1]
        if len(arg) >= 2 and arg[0] == "'" and arg[-1] == "'":
            return arg[1:-1]

        try:
            return int(arg)
        except ValueError:
            pass

        try:
            return float(arg)
        except ValueError:
            pass

        return arg

    def validate(self, program: list[tuple]) -> list[str]:
        """Return validation warnings for a parsed program."""
        warnings: list[str] = []

        has_terminal = any(
            instruction[0] in (Op.HALT, Op.FAIL) for instruction in program
        )
        if not has_terminal:
            warnings.append("WARNING: Program has no HALT or FAIL instruction")

        jump_ops = {Op.JMP, Op.JZ, Op.JNZ}
        program_length = len(program)
        for instruction in program:
            op = instruction[0]
            if op in jump_ops and len(instruction) > 1:
                target = instruction[1]
                if isinstance(target, int) and target >= program_length:
                    warnings.append(
                        "WARNING: Jump target "
                        f"{target} is out of bounds (program length {program_length})"
                    )

        if program and program[0][0] == Op.HALT:
            warnings.append(
                "WARNING: Program starts with HALT — may be a malformed response"
            )

        return warnings
