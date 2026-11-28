def probe_status(path, storage_ready):
    if path == "/live":
        return [200, "alive"]
    if path == "/ready":
        return [200, "ready"] if storage_ready else [503, "unavailable"]
    return [404, "not found"]
