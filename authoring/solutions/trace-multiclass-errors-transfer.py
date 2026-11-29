def recall_per_class(matrix):
    result = []
    for index, row in enumerate(matrix):
        total = sum(row)
        result.append(f"{row[index] / total:.3f}" if total else "unseen")
    return result
