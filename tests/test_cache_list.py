import pytest
from cache_project import CacheList, ContentItem

def test_basic_put_and_contains_moves_to_front():
    lst = CacheList(30)
    a = ContentItem(1, 10, "A", "x")
    b = ContentItem(2, 12, "B", "y")
    assert lst.put(a, 'mru') == 'INSERTED: ' + str(a)
    assert lst.put(b, 'mru') == 'INSERTED: ' + str(b)
    assert (1 in lst) is True
    assert lst.head.value.cid == 1
    assert lst.tail.value.cid == 2

def test_eviction_policies():
    lst = CacheList(20)
    a = ContentItem(1, 8, "A", "x")
    b = ContentItem(2, 8, "B", "y")
    c = ContentItem(3, 8, "C", "z")

    lst.put(a, 'mru')
    lst.put(b, 'mru')
    lst.put(c, 'lru')
    assert (1 in lst) is False
    assert (2 in lst) is True
    assert (3 in lst) is True

def test_update_space_checks():
    lst = CacheList(20)
    a = ContentItem(1, 10, "A", "x")
    b = ContentItem(2, 8, "B", "y")
    lst.put(a, 'mru')
    lst.put(b, 'mru')
    larger = ContentItem(1, 13, "A", "x2")
    assert lst.update(1, larger) == 'Cache miss!'
    smaller = ContentItem(1, 6, "A", "x3")
    assert lst.update(1, smaller) == 'UPDATED: ' + str(smaller)
