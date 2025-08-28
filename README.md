# Cache Simulator

A composable, testable, **multi-level in-memory cache** that routes items to **L1/L2/L3** via a deterministic hash.

Each level is a **doubly-linked list** in **MRU→LRU** order and supports insertion with configurable eviction,

lookups that promote to MRU,  **non-evicting updates** , and full string renderings compatible with classic doctests.

Graduate-level features include:  **O(1) lookups** ,  **time-aware hybrid eviction** ,  **write-through/write-back** ,

 **TTL/expiration** , **serialization (JSON + pickle)** with schema versioning,  **metrics** , and  **concurrency** .

---

## Table of Contents

* [Features](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#features)
* [Project Structure](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#project-structure)
* [Installation](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#installation)
* [Quick Start](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#quick-start)
* [Usage Examples](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#usage-examples)
* [API Overview](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#api-overview)
* [Eviction Policies](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#eviction-policies)
* [Update Semantics](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#update-semantics)
* [Serialization](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#serialization)
* [Metrics](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#metrics)
* [Concurrency Model](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#concurrency-model)
* [Design Notes](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#design-notes)
* [Testing](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#testing)
* [Roadmap](https://chatgpt.com/c/68af3288-af4c-8329-b2c5-6227fb254d3f#roadmap)

---

## Features

**Core**

* 3 cache levels (L1/L2/L3), routed by `hash(header) % 3`.
* Doubly-linked lists store items in **MRU→LRU** order.
* Insert with **`lru`** or **`mru`** eviction policy.
* Lookup promotes to MRU.
* **Non-evicting** in-place update of an existing item.
* Doctest-friendly string outputs (used by tests).
* **O(1) lookup** per level via `dict[cid -> Node]` for fast `in` and update.
* **Hybrid time-aware eviction** : TTL-first, then an LRU/LFU mix by score

  `score = w*age + (1-w)*(1/freq)` where `w∈[0,1]` (default 0.5).
* **TTL / expiration** : optional `ttl=` on insert/update.
* **Write-through / write-back** to a simulated `BackingStore`:

  * `write_through`: persist on every insert/update.
  * `write_back` (default): mark nodes dirty; flush on eviction/clear.
* **Serialization** (JSON & pickle) with schema versioning (schema `1`).
* **Metrics** : hits, misses, inserted, updated, evictions, bytes in/out, avg residency.
* **Concurrency** : per-level  **RWLocks** ; all mutations (including MRU promotion) occur under a write lock.

---

## Project Structure

```
.
├── pyproject.toml
├── README.md
├── src/
│   └── cache_project/
│       ├── __init__.py
│       ├── content_item.py      # ContentItem (hash routes to levels)
│       ├── node.py              # Doubly-linked node + timestamps/freq/TTL/dirty
│       ├── cache_list.py        # One cache level (O(1) map + hybrid eviction + TTL)
│       ├── cache.py             # 3-level facade + backing store + serialization
│       ├── backing_store.py     # Simple in-process persistence
│       ├── metrics.py           # Metrics aggregation helpers
│       └── rwlock.py            # Reader/Writer lock
├── tests/
│   ├── test_cache.py
│   ├── test_cache_list.py
│   └── test_doctest.py
└── examples/
    ├── demo.py                  # classic behavior
    └── advanced_demo.py         # TTL, hybrid eviction, write-back, serialization
```

---

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -U pip
pip install -e ".[dev]"
```

---

## Quick Start

```python
from cache_project import Cache, ContentItem

cache = Cache(200, write_policy='write_back')

# Insert (destination level determined by hash(header) % 3)
item = ContentItem(1000, 10, "Content-Type: 0", "0xA")
print(cache.insert(item, 'lru'))       # -> "INSERTED: CONTENT ID: ..."

# Lookup promotes to MRU; returns Node or "Cache miss!"
probe = ContentItem(1000, 0, "Content-Type: 0", "")
node = cache[probe]
print(node.value)                       # CONTENT ID: 1000 ...

# Non-evicting update (same cid)
updated = ContentItem(1000, 12, "Content-Type: 0", "0xB")
print(cache.__setitem__(1000, updated)) # -> "UPDATED: CONTENT ID: ..."

# Print all levels
print(cache)

# Clear (write_back flushes dirty nodes)
print(cache.clear())                    # -> "Cache cleared!"
```

Run the demos:

```bash
python examples/demo.py
python examples/advanced_demo.py
```

---

## Usage Examples

### Insert with TTL and Hybrid Eviction

```python
a = ContentItem(1, 20, "A", "payload")
print(cache.insert(a, 'hybrid', ttl=5.0))
```

### Update (non-evicting rule)

```python
a2 = ContentItem(1, 22, "A", "new")
print(cache.__setitem__(1, a2))  # succeeds if remaining + old_size >= new_size
```

### Serialization

```python
cache.to_json("snapshot.json")
restored = Cache.from_json("snapshot.json", lst_capacity=200)

cache.to_pickle("snapshot.pkl")
restored = Cache.from_pickle("snapshot.pkl", lst_capacity=200)
```

### Metrics

```python
print(cache.metrics)
# {'cache_hits': ..., 'cache_misses': ..., 'levels': [ {...}, {...}, {...} ]}
```

---

## API Overview

### `ContentItem`

```python
class ContentItem:
    def __init__(self, cid: int, size: int, header: str, content: str): ...
    def __hash__(self):  # sum(ord(c) for c in header) % 3
```

* `cid` is the identity (equality is by `cid`).
* **Routing** : `hash(item) → {0,1,2}` → L1/L2/L3.

### `CacheList` (single level)

Key methods:

* `put(content: ContentItem, evictionPolicy: str, ttl: float | None = None) -> str`
* `update(cid: int, content: ContentItem, ttl: float | None = None) -> str`
* `mruEvict()`, `lruEvict()`, `clear() -> str`
* `metrics -> dict` (read-only per-level metrics)
* `snapshot() -> list[dict]` (for serialization)

**String returns** (for doctest compatibility):

* `"INSERTED: <ContentItem ...>"`
* `"Cache miss!"`
* `"Content <cid> already in cache, insertion not allowed"`
* `"Cleared cache!"`

### `Cache` (3 levels; user-facing)

* `Cache(lst_capacity: int, write_policy='write_back')`
* `insert(content, evictionPolicy, ttl=None) -> str`
* `__getitem__(probe: ContentItem) -> Node | "Cache miss!"`
* `__setitem__(cid: int, content: ContentItem) -> str` *(non-evicting update)*
* `clear() -> str`
* `metrics -> dict`
* `to_json(path)`, `from_json(path, lst_capacity)`
* `to_pickle(path)`, `from_pickle(path, lst_capacity)`

> **TTL on update:** `Cache.__setitem__` mirrors the original API and does not expose `ttl`.
>
> If you need to refresh TTL on update:
>
> ```python
> level = cache.hierarchy[hash(new_content)]
> level.update(cid, new_content, ttl=10.0)
> ```

---

## Eviction Policies

* **`lru`** — evict **tail** (least recently used).
* **`mru`** — evict **head** (most recently used).
* **`hybrid`** — *time-aware* eviction:
  1. Evict **expired** entries first (TTL).
  2. Otherwise evict the coldest item by:

     ```
     score = w * age + (1 - w) * (1/freq)
     ```

     where `age = now - last_access`, `freq ≥ 1`, and `w ∈ [0,1]` (default `0.5`).

---

## Update Semantics

Updates are  **non-evicting** . An update succeeds **only if** there is enough space **without evicting** others:

```
remainingSpace + current_item_size >= new_item_size
```

Otherwise, `update` returns `"Cache miss!"`. This mirrors the original assignment’s behavior and keeps updates predictable.

---

## Serialization

Persist/restore cache contents including order, timestamps, TTLs, and dirty bits:

```python
cache.to_json("snapshot.json")
restored = Cache.from_json("snapshot.json", lst_capacity=200)

cache.to_pickle("snapshot.pkl")
restored = Cache.from_pickle("snapshot.pkl", lst_capacity=200)
```

Files carry **schema version** (`1`). The **backing store** contents are serialized with the snapshot.

---

## Metrics

Per-level metrics and top-level hit/miss aggregation:

* `hits`, `misses`, `inserted`, `updated`, `evictions`
* `bytes_in`, `bytes_out`
* `avg_residency` (seconds)

```python
print(cache.metrics)
# {
#   'cache_hits': ...,
#   'cache_misses': ...,
#   'levels': [
#     {'hits': ..., 'misses': ..., 'evictions': ..., 'avg_residency': ... , ...},
#     {...},
#     {...}
#   ]
# }
```

---

## Concurrency Model

* Each level (`CacheList`) is protected by a **Reader/Writer lock** (`RWLock`).
* Any mutation—including MRU move-to-head on access—occurs under a  **write lock** .
* Avoid long-running operations while holding locks; keep critical sections small.

---

## Design Notes

* **Routing** : `hash(header) % 3` is simple and deterministic (faithful to the coursework).
* **Data structure** : doubly-linked list + O(1) map balances update efficiency and fast lookup.
* **Time-aware** : nodes track `inserted_at`, `last_access`, `freq`, `expires_at`, `dirty`.
* **Persistence** : flexible write policy (`write_through` or `write_back`) and snapshot/restore.
* **Compatibility** : public signatures and string outputs match the classic doctest style.

---

## Testing

Run the full suite:

```bash
pytest
```

Doctest collection (if you want just doctests):

```bash
pytest -k doctest
```
