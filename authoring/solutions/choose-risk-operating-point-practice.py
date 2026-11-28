def operating_point(scores, labels, missed_cost):
    def rank(threshold):
        cost = 0
        for value, label in zip(scores, labels):
            alert = value >= threshold
            cost += int(alert and not label) + missed_cost * int(label and not alert)
        return cost, -threshold

    return f"{min((.25, .50, .75, 1.00), key=rank):.2f}"
