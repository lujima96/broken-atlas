def is_ready(charge, needs_repair):
    return charge >= 5 and not needs_repair


def count_ready(records):
    count = 0
    for charge, needs_repair in records:
        if is_ready(charge, needs_repair):
            count += 1
    return count
