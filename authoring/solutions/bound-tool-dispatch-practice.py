def dispatch_status(name, arguments, remaining):
    if name != "lookup":
        return "unknown"
    if remaining <= 0:
        return "budget"
    if not isinstance(arguments,dict) or set(arguments) != {"id"}:
        return "invalid"
    value=arguments["id"]
    return "ready" if isinstance(value,str) and 1<=len(value)<=40 else "invalid"
