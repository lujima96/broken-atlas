def write_decision(saved, key, payload):
    if key not in saved:
        return "created"
    return "replay" if saved[key] == payload else "conflict"
