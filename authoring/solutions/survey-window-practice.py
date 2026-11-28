def window_mean(readings, start, stop):
    window = readings[start:stop]
    if not window:
        return None
    return f"{sum(window) / len(window):.2f}"
