# Model Search and Architecture Lab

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
