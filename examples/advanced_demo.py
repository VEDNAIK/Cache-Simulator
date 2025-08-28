from cache_project import Cache, ContentItem
import time, os

def main():
    cache = Cache(50, write_policy='write_back')
    a = ContentItem(1, 10, "A", "x")
    b = ContentItem(2, 10, "B", "y")
    c = ContentItem(3, 35, "C", "z")

    print(cache.insert(a, 'hybrid', ttl=1.0))
    print(cache.insert(b, 'hybrid'))
    time.sleep(1.1)  # let 'a' expire

    # inserting 'c' should first evict expired 'a' via hybrid policy
    print(cache.insert(c, 'hybrid'))

    # update with write-back (marks dirty)
    b2 = ContentItem(2, 10, "B", "y2")
    print(cache.__setitem__(2, b2))

    # clearing flushes dirty nodes to backing store
    print(cache.clear())

    # serialize/restore
    cache2 = Cache(50)
    cache2.insert(ContentItem(4, 10, "D", "w"), 'hybrid')
    cache2.to_json("snapshot.json")
    cache3 = Cache.from_json("snapshot.json", lst_capacity=50)
    print(cache3)

if __name__ == "__main__":
    main()
