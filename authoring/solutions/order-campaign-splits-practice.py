def campaign_periods(row_ids):
    n = len(row_ids)
    first, second = 3 * n // 5, 4 * n // 5
    return {"train": row_ids[:first], "validation": row_ids[first:second], "test": row_ids[second:]}
