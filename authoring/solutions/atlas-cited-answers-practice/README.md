# Cited Atlas Answers

Python 3.12, standard library. From a fresh extraction run:

python verify.py
python -m unittest -v contract_tests test_regression

Read evaluation.json and inspect all three replay cases. They deliberately
contain one supported answer, one correct abstention, and one invalid quote.
The corpus preserves the 19 original Index Hall passage IDs. The small labeled
fixture demonstrates evaluation mechanics, not population-level model quality.

Optional live generation requires server environment variables OPENAI_API_KEY
and OPENAI_MODEL. Check spending and model compatibility first:

python live.py --question "When may the bridge reopen?"

The application verifies ID and quotation integrity. A human must still check
that each factual claim follows from its cited text. Never label this integrity
check as a complete hallucination detector. Record development decisions before
evaluating a fresh question set, and preserve invalid responses in all counts.
The independent build requires two different supporting sources for an answer.

Sources checked 2026-11-30:
- https://developers.openai.com/api/docs/guides/structured-outputs
- https://developers.openai.com/api/docs/guides/function-calling
