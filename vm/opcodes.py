"""Instruction set for SwarmVM."""

from enum import Enum, auto


class Op(Enum):
    """SwarmVM opcodes."""

    # Stack ops
    PUSH = auto()
    POP = auto()
    DUP = auto()
    SWAP = auto()

    # Math/Logic ops
    ADD = auto()
    SUB = auto()
    MUL = auto()
    DIV = auto()
    MOD = auto()
    EQ = auto()
    LT = auto()
    GT = auto()
    AND = auto()
    OR = auto()
    NOT = auto()

    # Control flow
    JMP = auto()
    JZ = auto()
    JNZ = auto()

    # Memory ops
    PUSH_MEM = auto()
    STORE = auto()

    # Agent ops
    CALL_TOOL = auto()
    YIELD_TO = auto()
    FETCH_MEM = auto()

    # Terminal
    HALT = auto()
    FAIL = auto()
