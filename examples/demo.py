from cache_project import Cache, ContentItem

def main():
    cache = Cache(205)
    content1 = ContentItem(1000, 10, "Content-Type: 0", "0xA")
    content2 = ContentItem(1003, 13, "Content-Type: 0", "0xD")
    print(cache.insert(content1, 'mru'))
    print(cache.insert(content2, 'mru'))
    print(cache[content1].value)
    print(cache)

if __name__ == "__main__":
    main()
