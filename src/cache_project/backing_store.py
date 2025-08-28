from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Dict, Optional
from .content_item import ContentItem

@dataclass
class StoredItem:
    cid: int
    size: int
    header: str
    content: str

class BackingStore:
    """A trivial in-process backing store to simulate persistence."""
    def __init__(self) -> None:
        self._store: Dict[int, StoredItem] = {}

    def write(self, item: ContentItem) -> None:
        self._store[item.cid] = StoredItem(item.cid, item.size, item.header, item.content)

    def read(self, cid: int) -> Optional[ContentItem]:
        s = self._store.get(cid)
        if not s:
            return None
        return ContentItem(s.cid, s.size, s.header, s.content)

    def delete(self, cid: int) -> None:
        self._store.pop(cid, None)

    def to_dict(self):
        return {cid: asdict(s) for cid, s in self._store.items()}

    @classmethod
    def from_dict(cls, data: dict) -> "BackingStore":
        bs = cls()
        for cid, s in data.items():
            bs._store[int(cid)] = StoredItem(**s)
        return bs
