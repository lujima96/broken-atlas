import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from settings import FOLDS, GAP


def fit_and_evaluate(rows):
    if len(rows)<80:
        raise ValueError("need at least 80 ordered rows")
    boundary=int(len(rows)*0.8)
    x=np.array([row["features"] for row in rows],dtype=float)
    y=np.array([row["label"] for row in rows],dtype=int)
    cv=TimeSeriesSplit(n_splits=FOLDS,gap=GAP)
    folds=[(train.tolist(),valid.tolist()) for train,valid in cv.split(x[:boundary])]
    pipeline=Pipeline([("impute",SimpleImputer()),("scale",StandardScaler()),("model",DummyClassifier())])
    grid=[{"model":[DummyClassifier(strategy="prior")]},
          {"model":[LogisticRegression(max_iter=300,random_state=17)],"model__C":[0.1,1.]},
          {"model":[HistGradientBoostingClassifier(max_iter=20,min_samples_leaf=5,early_stopping=False,random_state=17)],"model__max_leaf_nodes":[3,7]}]
    search=GridSearchCV(pipeline,grid,scoring="average_precision",cv=folds,n_jobs=1,error_score="raise",refit=True)
    search.fit(x[:boundary],y[:boundary])
    selected=search.best_estimator_
    scores=selected.predict_proba(x[boundary:])[:,1]
    baseline=DummyClassifier(strategy="prior").fit(x[:boundary],y[:boundary])
    candidates=[]
    for i,params in enumerate(search.cv_results_["params"]):
        candidates.append({"name":type(params["model"]).__name__,
            "parameters":{key:value for key,value in params.items() if key!="model"},
            "fold_scores":[float(search.cv_results_[f"split{k}_test_score"][i]) for k in range(FOLDS)],
            "mean":float(search.cv_results_["mean_test_score"][i])})
    report={"boundary":boundary,"holdout_rows":len(rows)-boundary,"folds":folds,
        "candidates":candidates,"selected":int(search.best_index_),
        "training_center":selected.named_steps["scale"].mean_.tolist(),
        "heldout_ap":float(average_precision_score(y[boundary:],scores)),
        "baseline_ap":float(average_precision_score(y[boundary:],baseline.predict_proba(x[boundary:])[:,1])),
        "heldout_scores":scores.tolist()}
    return report
