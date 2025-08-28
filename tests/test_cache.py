import pytest
from cache_project import Cache, ContentItem

def test_insert_and_getitem_and_setitem():
    cache = Cache(25)
    a = ContentItem(10, 8, "A", "a")
    d = ContentItem(11, 9, "D", "d")
    g = ContentItem(12, 8, "G", "g")

    assert cache.insert(a, 'mru') == 'INSERTED: ' + str(a)
    assert cache.insert(d, 'mru') == 'INSERTED: ' + str(d)
    node_a = cache[ContentItem(10, 0, "A", "")]
    assert getattr(node_a, "value").cid == 10
    assert cache.insert(g, 'mru') == 'INSERTED: ' + str(g)
    d2 = ContentItem(11, 9, "D", "d2")
    assert cache.__setitem__(11, d2) == 'UPDATED: ' + str(d2)
    assert cache.clear() == 'Cache cleared!'
