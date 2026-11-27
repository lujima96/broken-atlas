def net_strength(strength, interference):
    return strength - interference

def signal_margin(strength, interference, required):
    return net_strength(strength, interference) - required
