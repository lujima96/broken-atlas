def compare_april_rules(rows, risk_threshold):
    result = {name: {cell: 0 for cell in ("tp", "fp", "tn", "fn")}
              for name in ("charge", "risk")}
    for charge, risk, label in rows:
        decisions = {"charge": charge is not None and charge <= 45, "risk": risk >= risk_threshold}
        for name, alert in decisions.items():
            if label:
                result[name]["tp" if alert else "fn"] += 1
            else:
                result[name]["fp" if alert else "tn"] += 1
    return result
