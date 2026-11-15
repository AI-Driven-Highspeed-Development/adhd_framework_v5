from typing import Protocol


class MemoryPort(Protocol):
    def recall(self, key: str) -> str: ...
