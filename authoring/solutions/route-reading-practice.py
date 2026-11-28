def route_status(method, path):
    if path not in ("/readings", "/summary"):
        return 404
    if method == "GET":
        return 200
    if path == "/readings" and method == "POST":
        return 201
    return 405
