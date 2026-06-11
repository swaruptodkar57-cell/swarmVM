"""Agent memory for SwarmVM."""


class AgentMemory:
    """Key-value memory store for a SwarmVM agent."""

    def __init__(self) -> None:
        self._data: dict[object, object] = {}

    def read(self, addr: object) -> object:
        """Return the value stored at addr."""
        if addr not in self._data:
            raise KeyError(f"Address {addr} not in memory")
        return self._data[addr]

    def write(self, addr: object, value: object) -> None:
        """Store value at addr."""
        self._data[addr] = value

    def snapshot(self) -> dict[object, object]:
        """Return a copy of the internal memory dict."""
        return dict(self._data)

    def load(self, data: dict[object, object]) -> None:
        """Bulk-load key-value pairs into memory."""
        self._data.update(data)

    def __contains__(self, addr: object) -> bool:
        return addr in self._data
