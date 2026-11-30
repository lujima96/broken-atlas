def read_flag(value):
    if not isinstance(value,str):
        return None
    value=value.strip().lower()
    return True if value=="true" else False if value=="false" else None
