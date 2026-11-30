class TTLCache:
    def __init__(self, ttl, clock):
        self.ttl = ttl
        self.clock = clock
        self.entries = {}

    def get(self, key, load):
        now = self.clock()
        entry = self.entries.get(key)
        if entry is not None and now < entry[1]:
            return entry[0], True
        value = load()
        self.entries[key] = (value, now + self.ttl)
        return value, False

    def invalidate(self, key):
        self.entries.pop(key, None)
