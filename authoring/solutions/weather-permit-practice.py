def route_permission(escort, storm, bridge_open):
    if not bridge_open or (storm and not escort):
        return "closed"
    return "open"
