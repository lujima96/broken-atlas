def fit_charge_threshold(examples):
    candidates = [-1, *sorted({charge for charge, _ in examples if charge is not None})]

    def ranking(threshold):
        cost = 0
        for charge, outage in examples:
            alert = charge is not None and charge <= threshold
            if alert and not outage:
                cost += 1
            elif outage and not alert:
                cost += 1
        return cost, threshold

    return min(candidates, key=ranking)
