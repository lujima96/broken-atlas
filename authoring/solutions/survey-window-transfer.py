def flagged_positions(readings, start, limit):
    positions = []
    for position, reading in enumerate(readings[start:], start=start + 1):
        if reading >= limit:
            positions.append(position)
    return positions
