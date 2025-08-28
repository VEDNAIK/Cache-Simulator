from __future__ import annotations

class ContentItem:
    """A content record stored in the cache hierarchy."""
    def __init__(self, cid: int, size: int, header: str, content: str):
        self.cid = cid
        self.size = size
        self.header = header
        self.content = content

    def __hash__(self) -> int:
        return sum(ord(c) for c in self.header) % 3

    def __str__(self) -> str:
        return f"CONTENT ID: {self.cid} SIZE: {self.size} HEADER: {self.header} CONTENT: {self.content}"

    __repr__ = __str__

    def __eq__(self, other: object) -> bool:
        if isinstance(other, ContentItem):
            return self.cid == other.cid
        return False
