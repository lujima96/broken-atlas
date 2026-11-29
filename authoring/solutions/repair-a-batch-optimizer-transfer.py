def combine_batch_losses(parts):
    samples = sum(count for _, count in parts)
    if not samples:
        return "0.000"
    total = sum(mean * count for mean, count in parts)
    return f"{total / samples:.3f}"
