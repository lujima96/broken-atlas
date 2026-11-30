import json
from pathlib import Path
from data_source import dataset
from modeling import fit_and_evaluate


def main():
    report=fit_and_evaluate(dataset())
    if len(report["candidates"])!=5 or report["holdout_rows"]!=48:
        raise ValueError("wrong search population")
    path=Path("run-report.json")
    if not path.is_file():
        raise ValueError("Run python architecture_lab.py locally, then import run-report.json.")
    lab=json.loads(path.read_text())
    checks=lab.get("checks",{})
    if lab.get("format")!=1 or lab.get("project")!="architecture-lab" or lab.get("mode")!="native-synthetic" or set(checks)!=set(['cnn_shape', 'cnn_changed', 'cnn_reload_parity', 'transformer_shape', 'frozen_base_unchanged', 'adapter_changed', 'adapter_parameter_count', 'finite_scores']) or any(checks[k] is not True for k in checks):
        raise ValueError("incomplete native architecture evidence")
    Path("search-results.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Model search and architecture evidence verified")


if __name__ == "__main__":
    main()
