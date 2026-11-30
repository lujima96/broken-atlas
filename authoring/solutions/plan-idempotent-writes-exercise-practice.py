def key_valid(key):
    import re
    return isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key) is not None
