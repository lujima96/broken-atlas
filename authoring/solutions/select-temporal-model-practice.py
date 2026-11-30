def valid_fold(train, validation, gap):
    return bool(train and validation and min(validation) - max(train) - 1 >= gap)
