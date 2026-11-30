"""Temporal model search and a small native CNN/transformer adaptation lab."""
import json

MODELING = '''import numpy as np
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
'''

DATA = '''import random


def dataset():
    rng=random.Random(17)
    rows=[]
    for i in range(240):
        a,b=rng.uniform(-1,1),rng.uniform(-1,1)
        label=int((a>0)!=(b>0))
        if rng.random()<0.05:
            label=1-label
        rows.append({"features":[a,b],"label":label,"id":i})
    return rows
'''

LAB = '''"""Tiny synthetic CPU experiments: mechanics evidence, not benchmark scores."""
import argparse
import copy
import json
from pathlib import Path
import torch
from torch import nn


class TextModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.embedding=nn.Embedding(32,8)
        self.position=nn.Embedding(6,8)
        layer=nn.TransformerEncoderLayer(8,2,dim_feedforward=16,dropout=0.,batch_first=True)
        self.encoder=nn.TransformerEncoder(layer,1,enable_nested_tensor=False)
        self.head=nn.Linear(8,2)

    def features(self,tokens,mask):
        x=self.embedding(tokens)
        position=self.position(torch.arange(tokens.shape[1],device=tokens.device)).unsqueeze(0)
        encoded=self.encoder(x+position,src_key_padding_mask=mask)
        keep=(~mask).unsqueeze(-1)
        return (encoded*keep).sum(1)/keep.sum(1).clamp_min(1)

    def forward(self,tokens,mask):
        return self.head(self.features(tokens,mask))


def run():
    torch.set_num_threads(1)
    torch.manual_seed(17)
    images=torch.randn(16,1,8,8)
    labels=(images.mean((1,2,3))>0).long()
    cnn=nn.Sequential(nn.Conv2d(1,2,3,padding=1),nn.ReLU(),nn.AdaptiveAvgPool2d(1),nn.Flatten(),nn.Linear(2,2))
    before=copy.deepcopy(cnn.state_dict())
    opt=torch.optim.SGD(cnn.parameters(),lr=0.1)
    for _ in range(3):
        opt.zero_grad()
        loss=nn.functional.cross_entropy(cnn(images),labels)
        loss.backward()
        opt.step()
    cnn.eval()
    torch.save(cnn.state_dict(),"cnn.pt")
    clone=copy.deepcopy(cnn)
    clone.load_state_dict(torch.load("cnn.pt",weights_only=True))
    checks={"cnn_shape":list(cnn(images).shape)==[16,2],
        "cnn_changed":any(not torch.equal(before[k],v) for k,v in cnn.state_dict().items()),
        "cnn_reload_parity":torch.allclose(cnn(images),clone(images))}
    tokens=torch.randint(1,32,(12,6))
    tokens[:,-1]=0
    mask=tokens==0
    base=TextModel()
    opt=torch.optim.Adam(base.parameters(),lr=0.01)
    pretrain_labels=(tokens[:,0]%2).long()
    for _ in range(3):
        opt.zero_grad()
        nn.functional.cross_entropy(base(tokens,mask),pretrain_labels).backward()
        opt.step()
    torch.save(base.state_dict(),"synthetic-pretrained.pt")
    # This checkpoint was pretrained locally on a tiny synthetic task, not a
    # downloaded language model. finetune_hf.py supplies that separate exercise.
    base=TextModel()
    base.load_state_dict(torch.load("synthetic-pretrained.pt",weights_only=True))
    base.eval()
    for parameter in base.parameters():
        parameter.requires_grad_(False)
    frozen=copy.deepcopy(base.state_dict())
    a=nn.Parameter(torch.randn(2,8)*0.01)
    b=nn.Parameter(torch.zeros(2,2))
    old_a,old_b=a.detach().clone(),b.detach().clone()
    opt=torch.optim.Adam([a,b],lr=0.03)
    with torch.no_grad():
        features=base.features(tokens,mask)
        original=base(tokens,mask)
    adaptation_labels=(tokens[:,1]>16).long()
    for _ in range(3):
        opt.zero_grad()
        prediction=original+features@a.T@b.T
        nn.functional.cross_entropy(prediction,adaptation_labels).backward()
        opt.step()
    checks.update({"transformer_shape":list(original.shape)==[12,2],
        "frozen_base_unchanged":all(torch.equal(frozen[k],v) for k,v in base.state_dict().items()),
        "adapter_changed":not torch.equal(old_a,a) or not torch.equal(old_b,b),
        "adapter_parameter_count":a.numel()+b.numel()==20,
        "finite_scores":bool(torch.isfinite(original+features@a.T@b.T).all())})
    assert all(checks.values()),checks
    return {"format":1,"project":"architecture-lab","mode":"native-synthetic", "torch":torch.__version__,"checks":checks}


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",default="run-report.json")
    args=parser.parse_args()
    Path(args.out).write_text(json.dumps(run(),indent=2)+"\\n")
    print("Synthetic architecture checks passed")
'''

HF = '''"""Optional native adaptation of an actual pretrained BERT checkpoint."""
import copy
import json
import os
from pathlib import Path
import re
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from peft import LoraConfig, TaskType, get_peft_model


def main():
    torch.set_num_threads(1)
    torch.manual_seed(17)
    name="google/bert_uncased_L-2_H-128_A-2"
    revision=os.environ.get("ATLAS_BERT_REVISION","30b0a37ccaaa32f332884b96992754e246e48c5f")
    if not re.fullmatch("[0-9a-f]{40}",revision):
        raise ValueError("Pin the immutable model revision from its source page")
    tokenizer=AutoTokenizer.from_pretrained(name,revision=revision)
    base=AutoModelForSequenceClassification.from_pretrained(name,revision=revision,num_labels=2,use_safetensors=True)
    model=get_peft_model(base,LoraConfig(task_type=TaskType.SEQ_CLS,r=2,lora_alpha=4,lora_dropout=0.,target_modules=["query","value"]))
    rows=json.loads(Path("data/adaptation.json").read_text())
    train=[r for r in rows if r["split"]=="train"]
    validation=[r for r in rows if r["split"]=="validation"]
    heldout=[r for r in rows if r["split"]=="test"]
    def batch(items):
        return tokenizer([r["text"] for r in items],padding=True,truncation=True,max_length=64,return_tensors="pt")
    def accuracy(items):
        model.eval()
        with torch.no_grad():
            predicted=model(**batch(items)).logits.argmax(1)
        return float((predicted==torch.tensor([r["label"] for r in items])).float().mean())
    frozen={name:p.detach().clone() for name,p in model.named_parameters() if not p.requires_grad}
    opt=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=2e-4)
    best_score=-1.
    best=None
    for _ in range(3):
        model.train()
        opt.zero_grad()
        loss=model(**batch(train),labels=torch.tensor([r["label"] for r in train])).loss
        loss.backward()
        opt.step()
        score=accuracy(validation)
        if score>best_score:
            best_score=score
            best=copy.deepcopy(model.state_dict())
    model.load_state_dict(best)
    assert all(torch.equal(frozen[name],p) for name,p in model.named_parameters() if name in frozen)
    test_accuracy=accuracy(heldout)
    Path("adapter-results").mkdir(exist_ok=True)
    model.save_pretrained("adapter-results")
    tokenizer.save_pretrained("adapter-results")
    Path("adapter-results/report.json").write_text(json.dumps({"model":name,"revision":revision,"validation_accuracy":best_score,"test_accuracy":test_accuracy,"test_count":len(heldout),"limitation":"tiny original synthetic task; not a general language benchmark"},indent=2))


if __name__ == "__main__":
    main()
'''

CONTRACT = '''import copy
import unittest
from data_source import dataset
from modeling import fit_and_evaluate
from settings import FOLDS,GAP


class Contract(unittest.TestCase):
    def test_temporal_search_and_fit_isolation(self):
        rows=dataset()
        original=fit_and_evaluate(rows)
        self.assertEqual(len(original["folds"]),FOLDS)
        for train,validation in original["folds"]:
            self.assertGreaterEqual(min(validation)-max(train)-1,GAP)
            self.assertLess(max(validation),original["boundary"])
        self.assertEqual(len(original["candidates"]),5)
        self.assertEqual(original["selected"],max(range(5),key=lambda i:original["candidates"][i]["mean"]))
        self.assertTrue(0<=original["heldout_ap"]<=1)
        self.assertTrue(0<=original["baseline_ap"]<=1)
        self.assertEqual(len(original["heldout_scores"]),original["holdout_rows"])
        changed=copy.deepcopy(rows)
        for row in changed[original["boundary"]:]:
            row["features"]=[99.,-99.]
        other=fit_and_evaluate(changed)
        for key in ["selected","candidates","training_center","folds"]:
            self.assertEqual(original[key],other[key],key)
'''

REGRESSION = '''import unittest
from data_source import dataset
from modeling import fit_and_evaluate
from settings import GAP


class Regression(unittest.TestCase):
    def test_declared_gap_is_respected(self):
        report=fit_and_evaluate(dataset())
        self.assertTrue(all(min(valid)-max(train)-1>=GAP for train,valid in report["folds"]))
'''

LAB_CHECKS=['cnn_shape','cnn_changed','cnn_reload_parity','transformer_shape',
            'frozen_base_unchanged','adapter_changed','adapter_parameter_count','finite_scores']


def project(variant):
    folds,gap=(4,3) if variant=='transfer' else (3,2)
    runner=f'''import json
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
    checks=lab.get("checks",{{}})
    if lab.get("format")!=1 or lab.get("project")!="architecture-lab" or lab.get("mode")!="native-synthetic" or set(checks)!=set({LAB_CHECKS!r}) or any(checks[k] is not True for k in checks):
        raise ValueError("incomplete native architecture evidence")
    Path("search-results.json").write_text(json.dumps(report,indent=2)+"\\n")
    print("Model search and architecture evidence verified")


if __name__ == "__main__":
    main()
'''
    adaptation=[{'text':text,'label':label,'split':split} for split,pairs in [
        ('train',[('the lamp is dark',1),('the circuit failed',1),('no power at north',1),('battery is empty',1),('the lamp shines',0),('normal meter reading',0),('power is available',0),('station operates normally',0)]),
        ('validation',[('lamp has no power',1),('the beacon is healthy',0),('a broken circuit',1),('the meter looks normal',0)]),
        ('test',[('the light failed',1),('a bright working lamp',0),('battery has no charge',1),('steady power supply',0)])] for text,label in pairs]
    spec=f'''# Model Workshop contract

Implement modeling.fit_and_evaluate(rows). Rows contain features (two finite
numbers), label (0/1), and an ordered id. Require >=80 rows. The first 80 percent
are development, the remainder final holdout. Use TimeSeriesSplit(n_splits={folds},
gap={gap}) on development only. Use a Pipeline of SimpleImputer, StandardScaler,
and model with GridSearchCV(scoring="average_precision",n_jobs=1,error_score="raise").

Declare five candidates in order: DummyClassifier(strategy="prior"),
LogisticRegression(random_state=17,max_iter=300) with C=0.1 and C=1, then
HistGradientBoostingClassifier(random_state=17,max_iter=20,min_samples_leaf=5,
early_stopping=False) with max_leaf_nodes=3 and 7. Preserve the first grid row
on a mean-score tie. Refit the chosen candidate on development only.

Return boundary, holdout_rows, folds (pairs of index lists), candidates (name,
parameters excluding the estimator object, fold_scores, mean), selected (index),
training_center (fitted scaler mean), heldout_ap, baseline_ap (prior), and
heldout_scores (positive-class probabilities). All values must be JSON-safe.
Perturbing only the holdout cannot change development scores, chosen candidate,
folds, or training preprocessing. Write a regression catching an omitted gap.

The provided native architecture_lab.py performs a tiny synthetic CNN training
and reload, local transformer pretraining, and frozen-base low-rank adaptation.
Run it and import its report. This is mechanics evidence, not pretrained-language
model quality. The separate optional finetune_hf.py adapts a real pretrained BERT
using a pinned operator-selected revision and the provided original task fixture.
'''
    readme='''# Model Search and Architecture Lab

Use Python 3.12 in a fresh virtual environment:

python -m pip install -r requirements.txt
python -m unittest -v contract_tests test_regression
python -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu
python architecture_lab.py --out run-report.json
python verify.py

Import run-report.json into the browser workspace. Read search-results.json:
inspect every fold, candidate, baseline, and held-out probability. The small
ordered synthetic dataset is a controlled engineering task, not a claim about
real customer outcomes. The independent build changes to four folds and a
three-row gap. Compare its selected recipe without treating the old holdout
as fresh if you have already used its outcomes to change your design.

architecture_lab.py runs on CPU and writes cnn.pt and synthetic-pretrained.pt.
It checks shape, gradient updates, reload parity, and a frozen-base adapter.
The synthetic checkpoint has no pretrained language understanding.

Optional real pretrained adaptation:

python -m pip install -r adaptation_requirements.txt
python finetune_hf.py

The script pins revision 30b0a37ccaaa32f332884b96992754e246e48c5f from
https://huggingface.co/google/bert_uncased_L-2_H-128_A-2 . ATLAS_BERT_REVISION can
override it with another immutable 40-character commit. Review the model license
and download size. No paid GPU is required by the tiny CPU fixture, but downloads
need network access. The original 16-example task tests the workflow, not broad
language capability. The script selects on validation and evaluates four held-out
examples only after selection. Larger task-specific evidence is separate work.

Sources checked 2026-11-30:
- https://scikit-learn.org/1.6/modules/generated/sklearn.model_selection.TimeSeriesSplit.html
- https://scikit-learn.org/1.6/modules/generated/sklearn.model_selection.GridSearchCV.html
- https://docs.pytorch.org/tutorials/beginner/blitz/cifar10_tutorial.html
- https://huggingface.co/docs/transformers/peft
'''
    return dict(core={'modeling.py':MODELING},assets={'settings.py':f'FOLDS = {folds}\nGAP = {gap}\n',
        'data_source.py':DATA,'contract_tests.py':CONTRACT,'architecture_lab.py':LAB,'finetune_hf.py':HF,
        'data/adaptation.json':json.dumps(adaptation,indent=2),
        'requirements.txt':'numpy==2.0.2\nscipy==1.14.1\nscikit-learn==1.6.1\njoblib==1.4.0\nthreadpoolctl==3.5.0\n',
        'adaptation_requirements.txt':'transformers==4.51.3\npeft==0.15.2\n',
        'build-contract.md':spec,'.gitignore':'.venv/\n__pycache__/\n*.pt\nrun-report.json\nsearch-results.json\nadapter-results/\n'},
        readme=readme,regression=REGRESSION,runner=runner,packages=['numpy','scikit-learn'],
        report={'format':1,'project':'architecture-lab','mode':'native-synthetic','torch':'reference-fixture','checks':dict.fromkeys(LAB_CHECKS,True)},
        command='python architecture_lab.py --out run-report.json',
        defect={'modeling.py':MODELING.replace('n_splits=FOLDS,gap=GAP','n_splits=FOLDS,gap=0')},
        output='Model search and architecture evidence verified\n')
