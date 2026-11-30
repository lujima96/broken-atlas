def token_present(header):
    return isinstance(header, str) and header.startswith("Bearer ") and bool(header[7:].strip())
