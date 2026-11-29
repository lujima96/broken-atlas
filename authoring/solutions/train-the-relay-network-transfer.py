def classify_loss_curve(losses):
    if None in losses:
        return "nonfinite"
    if max(losses) - min(losses) < .0001:
        return "flat"
    return "rising" if losses[-1] > losses[0] else "improved"
