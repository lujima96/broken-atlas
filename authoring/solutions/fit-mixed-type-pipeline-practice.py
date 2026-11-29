def predict_toy_campaign(training, labels, later):
    import pandas as pd
    from sklearn.compose import ColumnTransformer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    from sklearn.tree import DecisionTreeClassifier

    if not later:
        return []
    prep = ColumnTransformer([
        ("job", OneHotEncoder(handle_unknown="ignore"), ["job"]),
        ("previous", StandardScaler(), ["previous"]),
    ])
    pipeline = Pipeline([("prep", prep), ("model", DecisionTreeClassifier(max_depth=1, random_state=19))])
    fields = ["job", "previous"]
    pipeline.fit(pd.DataFrame(training, columns=fields), labels)
    return pipeline.predict(pd.DataFrame(later, columns=fields)).tolist()
