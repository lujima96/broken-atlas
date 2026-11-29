def prior_scores(labels, count):
    from sklearn.dummy import DummyClassifier

    if count == 0:
        return []
    model = DummyClassifier(strategy="prior").fit([[0]] * len(labels), labels)
    return [f"{value:.2f}" for value in model.predict_proba([[0]] * count)[:, 1]]
