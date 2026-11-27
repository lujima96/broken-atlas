def count_reliable(scores, minimum):
    count = 0
    for score in scores:
        if score >= minimum:
            count += 1
    return count
