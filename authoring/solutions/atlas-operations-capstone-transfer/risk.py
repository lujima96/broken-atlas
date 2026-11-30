import math


def fit_model(rows):
    if not rows or {r["label"] for r in rows}!={0,1}:
        raise ValueError("training needs both classes")
    weight=bias=0.
    for _ in range(200):
        dw=db=0.
        for row in rows:
            x=row["charge"]/1000.
            p=1/(1+math.exp(-(weight*x+bias)))
            residual=p-row["label"]
            dw+=residual*x
            db+=residual
        weight-=0.5*dw/len(rows)
        bias-=0.5*db/len(rows)
    return {"version":"risk-v1","weight":weight,"bias":bias,"scale":1000.}


def validate_model(model):
    if not isinstance(model,dict) or set(model)!={"version","weight","bias","scale"}:
        raise ValueError("invalid model contract")
    if not isinstance(model["version"],str) or not model["version"]:
        raise ValueError("missing model version")
    if any(type(model[k]) not in (int,float) or not math.isfinite(model[k]) for k in ["weight","bias","scale"]) or model["scale"]<=0:
        raise ValueError("invalid model values")
    return model


def predict(model,charge):
    validate_model(model)
    if type(charge) is not int or not 0<=charge<=1000:
        raise ValueError("invalid charge")
    score=model["weight"]*(charge/model["scale"])+model["bias"]
    if not math.isfinite(score):
        raise ValueError("model score is not finite")
    p=1/(1+math.exp(-score)) if score>=0 else math.exp(score)/(1+math.exp(score))
    return round(p,6)
