def winding_steps(height, target, step, budget):
    if step <= 0:
        return 0
    turns = 0
    while height < target and turns < budget:
        height += step
        turns += 1
    return turns
