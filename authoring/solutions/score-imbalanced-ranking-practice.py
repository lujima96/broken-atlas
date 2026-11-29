def report_ap(labels, scores):
    from sklearn.metrics import average_precision_score

    return {"ap": f"{average_precision_score(labels, scores):.3f}",
            "prevalence": f"{sum(labels) / len(labels):.3f}"}
