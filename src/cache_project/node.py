from __future__ import annotations
import time
from .content_item import ContentItem

class Node:
    """Doubly linked node with cache metadata."""
    def __init__(self, content: ContentItem, ttl: float | None = None):
        self.value: ContentItem = content
        self.previous: Node | None = None
        self.next: Node | None = None
        self.inserted_at: float = time.time()
        self.last_access: float = self.inserted_at
        self.freq: int = 0
        self.expires_at: float | None = (self.inserted_at + ttl) if ttl else None
        self.dirty: bool = False  # for write-back

    def touch(self) -> None:
        self.last_access = time.time()
        self.freq += 1

    def expired(self) -> bool:
        return self.expires_at is not None and time.time() >= self.expires_at

    def __str__(self) -> str:
        # Preserve legacy behavior for doctests
        return str(self.value)

    __repr__ = __str__
