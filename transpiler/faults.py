"""Fault categories and reporting for transpilation failures."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class FaultType(Enum):
    PARSE_ERROR = "parse_error"
    INVALID_OPCODE = "invalid_opcode"
    RUNTIME_ERROR = "runtime_error"
    EMPTY_OUTPUT = "empty_output"
    MISSING_HALT = "missing_halt"
    JUMP_OOB = "jump_out_of_bounds"


@dataclass
class FaultReport:
    fault_type: FaultType
    raw_llm_output: str
    error_message: str
    line_number: Optional[int] = None
    model: Optional[str] = None
    puzzle_id: Optional[str] = None
    recovered: bool = False
