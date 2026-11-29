# Before the Call

Train and evaluate a pre-call classifier for subscription to a term deposit
on historical UCI Bank Marketing campaigns. The task is an offline portfolio
exercise about outreach prioritization.

## Reproduce the work

Use Python 3.12. From this directory create and activate a virtual environment,
then install the pinned packages and run the tests.

```sh
python -m venv .venv
```

Activate it with `source .venv/bin/activate` on Linux or macOS or with
`.venv\Scripts\Activate.ps1` in PowerShell. Then run:

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_calls bank_contract
python evaluate_calls.py data/practice.csv --out sample-evaluation
python fetch_data.py
python evaluate_calls.py data/bank-additional-full.csv --out full-evaluation
```

Use a new output directory per run. The sample is for quick verification.
The portfolio evaluation uses all 41,188 source rows. The full-data command
copies the known CSV member from a checksum-pinned UCI archive.

## Prediction contract and split

Predict before the call. Use a six-column allowlist of known client details
and earlier campaign history. Exclude the label, current call duration, and
current contact descriptors. Treat 999 in the days-since-prior-contact field
as missing history, and keep the categorical unknown values explicit.
Fit preprocessing and models on the earliest 60% of rows. Use the next 20%
to select the classifier by average precision and choose the operating threshold
by the validation cost. Report the scores and the fixed decision policy on the
last 20%. Source order is chronological. Exact dates and client identifiers
are unavailable in this extract, so repeat contacts may cross a boundary.

## Evidence and error analysis

The prior baseline has a constant score and its held-out average precision
equals the held-out positive rate. On full data, the reference run selects
logistic regression on validation. It reaches about 0.428 average precision
on the later period, compared with 0.308 for the prior baseline and 0.331
for the shallow tree. The later positive rate is higher than the training
rate. Report that change and avoid using the result as evidence for a future
campaign without a new evaluation.

The policy uses a nine-to-one illustrative cost for missed subscriptions
relative to unproductive calls. This variant limits the planned validation call rate to 20%. The later
full-data replay calls about 7% of rows and catches about 15% of
subscriptions. Compare the lower workload to the additional misses from
the same offline evaluation. The validation constraint applies to the
validation distribution, so check the realized later call rate. Use `report.json` for confusion counts,
precision, recall, and two slices based on prior contact history. Inspect
both slice sizes and rates before drawing a conclusion. Use `errors.csv`
to trace one missed subscription and one unproductive call to its input
row index. These scores do not establish the causal benefit of making a call.
Job and lending fields can carry historical bias, so slice results by contact
history alone do not establish fairness.

For a portfolio walkthrough, show the prediction-time allowlist, the test
that catches a leaked feature, the reason for the split, and one held-out
error you can explain. Discuss how you would collect evidence before changing
the rule, including outcomes and call capacity for a more recent campaign.

## Data attribution

Moro, S., Rita, P., and Cortez, P. (2014). Bank Marketing. UCI Machine
Learning Repository. DOI 10.24432/C5K306. CC BY 4.0.

- Dataset and citation https://doi.org/10.24432/C5K306
- License https://creativecommons.org/licenses/by/4.0/
- The bundled practice file retains eight columns from every 100th row
  of bank-additional-full.csv in source order, starting at the first row.
