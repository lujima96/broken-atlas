def can_signal(strength, interference):
    return strength - interference >= 3


def count_clear(observations):
    count = 0
    for strength, interference in observations:
        if can_signal(strength, interference):
            count += 1
    return count
