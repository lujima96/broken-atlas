def read_port(value):
    if not isinstance(value,str) or not value.isascii() or not value.isdecimal():
        return None
    port=int(value)
    return port if 1<=port<=65535 else None
