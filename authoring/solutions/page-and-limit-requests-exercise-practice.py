def page_size(requested, default, maximum):
    if not requested:
        return default
    if not (requested.isascii() and requested.isdigit()):
        return None
    return min(max(int(requested), 1), maximum)
