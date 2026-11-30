def safe_rate(count, total):
    return format(count/total,".4f") if total else None
