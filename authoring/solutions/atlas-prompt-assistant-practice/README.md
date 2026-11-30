# Prompt Forge

Python 3.12 standard library is sufficient for the offline project.

python verify.py
python -m unittest -v contract_tests test_regression

Read build-contract.md. Add tests for a refusal, incomplete envelope, unknown
tool, repeated call, conflicting call ID, missing passage, and exhausted budget.
Compare two prompt versions on a labeled development set, then freeze the
model, prompt, schema, and budgets before evaluating separate questions.

Optional live run: configure OPENAI_API_KEY and OPENAI_MODEL in your terminal
environment. Choose a model that supports the declared tool and output schema.
Check account limits and spending before invoking:

python live.py --question "Look up north and extract its charge."

This may make up to three provider rounds, with up to three HTTP attempts per
round. A timed-out attempt may still be billable. Do not put secrets in source,
browser state, screenshots, request logs, or this README. The endpoint is fixed
to the official HTTPS Responses API. The transport requests store=false.

Replay fixtures demonstrate application behavior; label any live experiment
separately and retain model, prompt, schema version, failures, and usage.
The independent build lowers the charge ceiling to 500 and the tool budget to 1.

Sources checked 2026-11-30:
- https://developers.openai.com/api/docs/guides/structured-outputs
- https://developers.openai.com/api/docs/guides/function-calling
