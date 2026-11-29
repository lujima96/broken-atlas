def confusion_counts(actual, predicted, classes):
    matrix = [[0] * classes for _ in range(classes)]
    for truth, prediction in zip(actual, predicted):
        matrix[truth][prediction] += 1
    return matrix
