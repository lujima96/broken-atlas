def fold_gap(train, validation):
    return min(validation) - max(train) - 1 if train and validation else None
