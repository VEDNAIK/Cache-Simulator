from __future__ import annotations
from typing import Optional, Literal
import json, pickle
from .cache_list import CacheList
from .content_item import ContentItem
from .node import Node
from .backing_store import BackingStore
from .metrics import Metrics

SchemaVersion = 1

class Cache:
    """A 3-level cache (hash table with 3 buckets -> L1/L2/L3).

    Extensions:
      - Write-through / write-back to a BackingStore
      - Serialization (JSON/Pickle) with schema version
      - TTL support
      - Metrics aggregation
    """
    def __init__(self, lst_capacity: int, *, write_policy: Literal['write_through','write_back']='write_back'):
        self.hierarchy = [CacheList(lst_capacity), CacheList(lst_capacity), CacheList(lst_capacity)]
        self.size = 3
        self.write_policy = write_policy
        self.backing = BackingStore()
        self._metrics = Metrics()

    def __str__(self) -> str:
        result = ""
        for i, cachelist in enumerate(self.hierarchy):
            result += f"L{i+1} CACHE:\n{cachelist}\n"
        return result

    __repr__ = __str__

    # ---------- Core ops ----------
    def insert(self, content: ContentItem, evictionPolicy: str, *, ttl: float | None = None) -> str:
        index = hash(content)
        out = self.hierarchy[index].put(content, evictionPolicy, ttl=ttl)
        if out.startswith('INSERTED'):
            if self.write_policy == 'write_through':
                self.backing.write(content)
        return out

    def __getitem__(self, content: ContentItem) -> Node | str:
        index = hash(content)
        node = self.hierarchy[index]._map.get(content.cid)
        if not node:
            self._metrics.misses += 1
            return "Cache miss!"
        # Access path moves to head and touches
        # Use public __contains__ to trigger move & hit accounting
        if content.cid in self.hierarchy[index]:
            self._metrics.hits += 1
            return self.hierarchy[index]._map[content.cid]
        else:
            self._metrics.misses += 1
            return "Cache miss!"

    def __setitem__(self, cid: int, content: ContentItem) -> str:
        index = hash(content)
        out = self.hierarchy[index].update(cid, content)
        if out.startswith('UPDATED'):
            if self.write_policy == 'write_through':
                self.backing.write(content)
        return out

    def clear(self) -> str:
        # On clear, if write-back, flush dirty entries to backing
        if self.write_policy == 'write_back':
            for level in self.hierarchy:
                for cid, node in list(level._map.items()):
                    if node.dirty:
                        self.backing.write(node.value)
                        node.dirty = False
        for cl in self.hierarchy:
            cl.clear()
        return "Cache cleared!"

    # ---------- Serialization ----------
    def to_json(self, path: str) -> None:
        data = {
            "schema": SchemaVersion,
            "levels": [cl.snapshot() for cl in self.hierarchy],
            "write_policy": self.write_policy,
            "backing": self.backing.to_dict(),
        }
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)

    @classmethod
    def from_json(cls, path: str, lst_capacity: int) -> "Cache":
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if data.get("schema") != SchemaVersion:
            raise ValueError("Unsupported schema version")
        cache = cls(lst_capacity, write_policy=data.get("write_policy","write_back"))
        # restore backing
        from .backing_store import BackingStore
        cache.backing = BackingStore.from_dict(data.get("backing", {}))
        # restore levels
        for level, snapshot in zip(cache.hierarchy, data.get("levels", [])):
            for item in snapshot:
                ci = ContentItem(item["cid"], item["size"], item["header"], item["content"])
                # insert without eviction policy concern; ensure space
                level.put(ci, 'lru')
                node = level._map[ci.cid]
                node.inserted_at = item["inserted_at"]
                node.last_access = item["last_access"]
                node.freq = item["freq"]
                node.expires_at = item["expires_at"]
                node.dirty = item["dirty"]
        return cache

    def to_pickle(self, path: str) -> None:
        data = {
            "schema": SchemaVersion,
            "write_policy": self.write_policy,
            "backing": self.backing.to_dict(),
            "levels": [cl.snapshot() for cl in self.hierarchy],
        }
        with open(path, 'wb') as f:
            pickle.dump(data, f)

    @classmethod
    def from_pickle(cls, path: str, lst_capacity: int) -> "Cache":
        with open(path, 'rb') as f:
            data = pickle.load(f)
        if data.get("schema") != SchemaVersion:
            raise ValueError("Unsupported schema version")
        cache = cls(lst_capacity, write_policy=data.get("write_policy","write_back"))
        from .backing_store import BackingStore
        cache.backing = BackingStore.from_dict(data.get("backing", {}))
        for level, snapshot in zip(cache.hierarchy, data.get("levels", [])):
            for item in snapshot:
                ci = ContentItem(item["cid"], item["size"], item["header"], item["content"])
                level.put(ci, 'lru')
                node = level._map[ci.cid]
                node.inserted_at = item["inserted_at"]
                node.last_access = item["last_access"]
                node.freq = item["freq"]
                node.expires_at = item["expires_at"]
                node.dirty = item["dirty"]
        return cache

    # ---------- Metrics ----------
    @property
    def metrics(self) -> dict:
        out = {
            "cache_hits": self._metrics.hits,
            "cache_misses": self._metrics.misses,
            "levels": [cl.metrics for cl in self.hierarchy],
        }
        return out
