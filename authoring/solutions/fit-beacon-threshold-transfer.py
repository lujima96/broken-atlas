def choose_operating_threshold(examples, candidates, missed_cost):
    def ranking(threshold):
        cost = 0
        for charge, outage in examples:
            alert = charge is not None and charge <= threshold
            if alert and not outage:
                cost += 1
            elif outage and not alert:
                cost += missed_cost
        return cost, threshold

    return min(candidates, key=ranking)
