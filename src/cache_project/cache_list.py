from __future__ import annotations
from typing import Dict, Optional
from .node import Node
from .content_item import ContentItem
from .rwlock import RWLock
from .metrics import Metrics

class CacheList:
    """A single doubly-linked cache level (MRU at head, LRU at tail).

    Extensions:
      - O(1) lookup via self._map: Dict[cid, Node]
      - TTL expiration: evict/skip expired entries on access
      - Time-aware eviction: prefer expired, else hybrid LRU/LFU score
      - RWLock-protected mutations for safe concurrency
      - Metrics collection
    """
    def __init__(self, size: int, *, hybrid_weight: float = 0.5):
        self.head: Optional[Node] = None
        self.tail: Optional[Node] = None
        self.maxSize: int = size
        self.remainingSpace: int = size
        self.numItems: int = 0
        self._map: Dict[int, Node] = {}
        self._lock = RWLock()
        self._metrics = Metrics()
        # weight in [0,1]: 1.0 -> pure LRU, 0.0 -> pure LFU
        self.hybrid_weight: float = hybrid_weight

    # ---------- rendering ----------
    def __str__(self) -> str:
        result = f"REMAINING SPACE:{self.remainingSpace}\nITEMS:{self.numItems}\nLIST:\n"
        cur = self.head
        while cur:
            result += f"[{cur.value}]\n"
            cur = cur.next
        return result

    __repr__ = __str__

    def __len__(self) -> int:
        return self.numItems

    # ---------- internals ----------
    def _attach_head(self, node: Node) -> None:
        node.previous = None
        node.next = self.head
        if self.head:
            self.head.previous = node
        self.head = node
        if not self.tail:
            self.tail = node

    def _detach(self, node: Node) -> None:
        if node.previous:
            node.previous.next = node.next
        if node.next:
            node.next.previous = node.previous
        if node is self.head:
            self.head = node.next
        if node is self.tail:
            self.tail = node.previous
        node.previous = node.next = None

    def _move_to_head(self, node: Node) -> None:
        if node is self.head:
            return
        self._detach(node)
        self._attach_head(node)

    def _evict_node(self, node: Node) -> None:
        self._detach(node)
        self.remainingSpace += node.value.size
        self.numItems -= 1
        self._map.pop(node.value.cid, None)
        self._metrics.record_eviction(node.inserted_at)

    def _evict_expired(self) -> bool:
        # Scan for any expired node, remove first found (O(n), acceptable for extension)
        cur = self.tail  # likely older
        while cur:
            if cur.expired():
                self._evict_node(cur)
                return True
            cur = cur.previous
        return False

    def _score(self, node: Node) -> float:
        # Hybrid recency/frequency score: smaller is colder
        # recency: larger (more recent) -> bigger score, but we want colder => use age
        # age = now - last_access
        import time as _t
        age = _t.time() - node.last_access
        freq = max(1, node.freq)
        # combine: w*age + (1-w)*(1/freq)
        return self.hybrid_weight * age + (1.0 - self.hybrid_weight) * (1.0 / freq)

    def _evict_hybrid(self) -> None:
        # If expired exists, evict that first
        if self._evict_expired():
            return
        # else choose node with highest "coldness" (max score)
        worst = None
        worst_score = -1.0
        cur = self.tail  # likely older near tail
        while cur:
            s = self._score(cur)
            if s > worst_score:
                worst = cur
                worst_score = s
            cur = cur.previous
        if worst is not None:
            self._evict_node(worst)

    # ---------- public API ----------
    def __contains__(self, cid: int) -> bool:
        with self._lock.write_locked():  # moves to head, so write
            node = self._map.get(cid)
            if not node:
                return False
            if node.expired():
                self._evict_node(node)
                return False
            node.touch()
            self._move_to_head(node)
            self._metrics.hits += 1
            return True

    def put(self, content: ContentItem, evictionPolicy: str, *, ttl: float | None = None) -> str:
        with self._lock.write_locked():
            if content.size > self.maxSize:
                return "Insertion not allowed"
            existing = self._map.get(content.cid)
            if existing is not None and not existing.expired():
                return f"Content {content.cid} already in cache, insertion not allowed"
            # If expired entry with same cid exists, remove it first
            if existing is not None and existing.expired():
                self._evict_node(existing)

            while self.remainingSpace < content.size:
                if evictionPolicy == 'lru':
                    if self.tail:
                        self._evict_node(self.tail)
                    else:
                        break
                elif evictionPolicy == 'mru':
                    if self.head:
                        self._evict_node(self.head)
                    else:
                        break
                else:  # hybrid/time-aware
                    self._evict_hybrid()

            new_node = Node(content, ttl=ttl)
            self._attach_head(new_node)
            self._map[content.cid] = new_node
            self.remainingSpace -= content.size
            self.numItems += 1
            self._metrics.inserted += 1
            self._metrics.bytes_in += content.size
            return f"INSERTED: {content}"

    def update(self, cid: int, content: ContentItem, *, ttl: float | None = None) -> str:
        with self._lock.write_locked():
            node = self._map.get(cid)
            if not node or node.expired():
                # If expired present, evict it
                if node and node.expired():
                    self._evict_node(node)
                self._metrics.misses += 1
                return "Cache miss!"

            old_size = node.value.size
            # Move to head
            node.touch()
            self._move_to_head(node)

            # Non-evicting update rule
            if self.remainingSpace + old_size < content.size:
                self._metrics.misses += 1
                return "Cache miss!"

            # Apply TTL change if provided
            if ttl is not None:
                import time as _t
                node.expires_at = _t.time() + ttl

            # Adjust accounting
            self.remainingSpace += old_size
            self.remainingSpace -= content.size
            node.value = content
            node.dirty = True  # mark dirty for write-back
            self._metrics.updated += 1
            return f"UPDATED: {content}"

    def mruEvict(self) -> None:
        with self._lock.write_locked():
            if not self.head:
                return
            self._evict_node(self.head)

    def lruEvict(self) -> None:
        with self._lock.write_locked():
            if not self.tail:
                return
            self._evict_node(self.tail)

    def clear(self) -> str:
        with self._lock.write_locked():
            cur = self.head
            while cur:
                nxt = cur.next
                self._map.pop(cur.value.cid, None)
                cur.previous = cur.next = None
                cur = nxt
            self.head = self.tail = None
            self.remainingSpace = self.maxSize
            self.numItems = 0
            return "Cleared cache!"

    # ---------- metrics & inspection ----------
    @property
    def metrics(self) -> dict:
        return self._metrics.to_dict()

    def snapshot(self) -> list[dict]:
        """Return a serializable snapshot of items in MRU→LRU order."""
        out = []
        cur = self.head
        while cur:
            out.append({
                "cid": cur.value.cid,
                "size": cur.value.size,
                "header": cur.value.header,
                "content": cur.value.content,
                "inserted_at": cur.inserted_at,
                "last_access": cur.last_access,
                "freq": cur.freq,
                "expires_at": cur.expires_at,
                "dirty": cur.dirty,
            })
            cur = cur.next
        return out
