from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from bank_data import CATEGORICAL, NUMERIC


def preprocess():
    numeric = Pipeline([
        ("impute", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)),
        ("scale", StandardScaler()),
    ])
    return ColumnTransformer([
        ("numeric", numeric, list(NUMERIC)),
        ("categorical", OneHotEncoder(handle_unknown="ignore"), list(CATEGORICAL)),
    ])


def build_models():
    return {
        "prior": DummyClassifier(strategy="prior"),
        "logistic": Pipeline([("prepare", preprocess()), ("model", LogisticRegression(max_iter=400, random_state=19))]),
        "tree": Pipeline([("prepare", preprocess()), ("model", DecisionTreeClassifier(max_depth=4, min_samples_leaf=8, random_state=19))]),
    }
