def attention_pool(scores, values):
    import math
    if not scores or len(scores) != len(values):
        return None
    weights = [math.exp(s-max(scores)) for s in scores]
    return format(sum(w*v for w,v in zip(weights,values))/sum(weights),".4f")
