import doctest, cache_project

def test_doctest_package():
    doctest.testmod(cache_project.content_item, verbose=False)
    doctest.testmod(cache_project.node, verbose=False)
    doctest.testmod(cache_project.cache_list, verbose=False)
    doctest.testmod(cache_project.cache, verbose=False)
