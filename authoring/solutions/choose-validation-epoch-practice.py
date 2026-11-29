def choose_checkpoint(epochs):
    if not epochs:
        return 0
    return max(epochs, key=lambda entry: (entry[1], -entry[0]))[0]
