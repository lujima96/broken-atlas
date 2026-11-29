def envelope_status(media, length):
    if media.split(";", 1)[0].strip().lower() != "application/json":
        return 415
    if length > 8192:
        return 413
    if length <= 0:
        return 400
    return 200
