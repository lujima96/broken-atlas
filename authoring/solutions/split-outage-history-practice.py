def chronological_splits(cutoffs, validation_start, test_start, observed_through):
    parts = {name: [] for name in ("train", "validation", "test", "gap", "incomplete")}
    for cutoff in cutoffs:
        end = cutoff + 24
        if end > observed_through:
            part = "incomplete"
        elif cutoff < validation_start:
            part = "train" if end <= validation_start else "gap"
        elif cutoff < test_start:
            part = "validation" if end <= test_start else "gap"
        else:
            part = "test"
        parts[part].append(cutoff)
    return parts
