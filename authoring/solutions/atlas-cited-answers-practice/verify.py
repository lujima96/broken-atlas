import json
from pathlib import Path
from pipeline import evaluate


def main():
    corpus=json.loads(Path("data/manual.json").read_text())
    fixtures=json.loads(Path("data/holdout.json").read_text())
    responses=json.loads(Path("fixtures/responses.json").read_text())
    result=evaluate(corpus,fixtures,lambda id,question,context:responses[id])
    expected={"questions":3,"answerable":2,"unsupported":1,"supported_coverage":0.5,"false_accept_rate":0.0,"citation_precision":1.0,"invalid":1}
    if result["metrics"]!=expected:
        raise ValueError("evaluation differs: "+str(result["metrics"]))
    Path("evaluation.json").write_text(json.dumps(result,indent=2)+"\n")
    print("Grounded replay verified")


if __name__ == "__main__":
    main()
