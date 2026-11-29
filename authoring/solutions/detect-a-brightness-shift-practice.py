def shift_state(values, reference, minimum, threshold):
    if len(values) < minimum:
        return "collecting"
    delta = abs(sum(values) / len(values) - reference)
    return "shifted" if delta >= threshold else "steady"
