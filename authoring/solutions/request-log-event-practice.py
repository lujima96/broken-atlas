def request_event(method, path, status):
    known_methods = {"GET", "POST", "PUT", "DELETE"}
    routes = {"/live", "/ready", "/readings"}
    return {
        "method": method if method in known_methods else "OTHER",
        "route": path if path in routes else "unknown",
        "status": status,
    }
