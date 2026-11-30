def most_common(words):
    counts = {}
    for word in words:
        counts[word] = counts.get(word, 0) + 1
    best = None
    for word in counts:
        if best is None or counts[word] > counts[best]:
            best = word
    return best
