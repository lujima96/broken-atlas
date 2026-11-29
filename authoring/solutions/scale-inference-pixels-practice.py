def normalize_pixels(pixels, count):
    if not isinstance(pixels, list) or len(pixels) != count:
        return None
    if any(type(value) is not int or not 0 <= value <= 255 for value in pixels):
        return None
    return [f"{value / 255:.3f}" for value in pixels]
