"""Stack implementation for SwarmVM."""


class StackUnderflowError(Exception):
    """Raised when an operation requires stack values but the stack is empty."""


class Stack:
    """Stack-backed execution operand stack."""

    def __init__(self) -> None:
        self._data: list[object] = []

    def push(self, value: object) -> None:
        """Append a value to the stack."""
        self._data.append(value)

    def pop(self) -> object:
        """Remove and return the top value."""
        if not self._data:
            raise StackUnderflowError("Stack underflow")
        return self._data.pop()

    def peek(self) -> object:
        """Return the top value without removing it."""
        if not self._data:
            raise StackUnderflowError("Stack underflow")
        return self._data[-1]

    def __len__(self) -> int:
        return len(self._data)

    def snapshot(self) -> list[object]:
        """Return a shallow copy of the internal stack."""
        return list(self._data)

    def is_empty(self) -> bool:
        """Return whether the stack is empty."""
        return len(self._data) == 0
