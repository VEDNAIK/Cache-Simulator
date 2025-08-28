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
