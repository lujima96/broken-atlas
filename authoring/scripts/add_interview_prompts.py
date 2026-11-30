"""Attach interview walkthrough prompts to each chapter.

The Portfolio view shows these beside each chapter project. Answers are saved
as notes in local progress. Prompts ask for evidence from the learner's own
build: a trace, a failure case, a tradeoff, and a change in requirements.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHAPTERS = ROOT / 'src/content/chapters.json'

PROMPTS = {
    'ember-road': [
        'Walk through your beacon commission function line by line for one input. Which values change, and when?',
        'Name one boundary value your tests check and explain why an off-by-one comparison would fail it.',
        'What is the difference between printing a result and returning it? Give an example from your code.',
    ],
    'ashen-reach': [
        'Trace your courier dispatch on an input with one invalid parcel and one parcel that does not fit. What does each branch do?',
        'Why does validation happen before the capacity check? What bug appears if you swap them?',
        'If the reserve rule changed to a percentage of capacity, which lines would you change and which tests would you add?',
    ],
    'signal-ridge': [
        'Explain how you split Relay at Dawn into functions. What does each one return, and why there?',
        'When would you switch the duplicate check from a list to a set? Describe the cost of each in plain terms.',
        'Describe a missing dictionary field your code handles and the default you chose.',
    ],
    'surveyors-trail': [
        'Walk through how your survey keeps the first reading per site while preserving encounter order.',
        'Show one input where an empty result is the correct answer. How does your output report it?',
        'The independent variant changed which reading to keep. What did you change, and what stayed the same?',
    ],
    'relayworks': [
        'Run your Relay Report CLI from a fresh ZIP. What command do you use, and what exit status does a malformed file give?',
        'Pick one regression test you wrote. Which past or likely bug does it prevent?',
        'Why are parsing and report formatting in separate modules? What would be harder if they were combined?',
    ],
    'instrument-workshop': [
        'How does your Gauge Audit tell a missing reading apart from a valid zero? Show the test that proves it.',
        'Explain how you set up a fresh virtual environment for this project and why you pin or omit dependencies.',
        'Which value did you model with a dataclass, and what does frozen=True protect against?',
    ],
    'ledger-vault': [
        'Walk through one POST request to the Beacon Ledger API from JSON body to database row. Where is input validated?',
        'Why do you use bound query parameters? Describe the attack they prevent.',
        'Show a rejected request and explain why the database is unchanged afterward.',
        'Which status code does your API return for malformed JSON, and why not 500?',
    ],
    'watchtower': [
        'Explain your schema migration. How do you know version-zero readings survive the upgrade?',
        'What is the difference between your liveness and readiness checks? What should a load balancer do with each?',
        'Describe how you would roll back a release that broke the migration.',
        'Walk through the CI workflow. Which failure would stop a merge?',
    ],
    'survey-archive': [
        'How does your pipeline guarantee that a feature row uses only readings before its cutoff? Show the regression test.',
        'Why do you normalize timezone offsets before deduplicating events?',
        'Explain what lands in rejected.csv and why keeping it is better than silently dropping rows.',
    ],
    'forecast-spire': [
        'Explain how you labeled outages and why some rows were removed near the period boundaries.',
        'Compare your fitted threshold with the always-healthy baseline. What does the baseline teach you about the metric?',
        'If a missed outage costs five times a false alarm, how would your chosen threshold change?',
    ],
    'gradient-observatory': [
        'Derive the logistic regression gradient you implemented in one or two sentences, then point to the line that computes it.',
        'Show the loss curve for a learning rate that overshoots. How did you diagnose it?',
        'Why is the scaler fitted on training only? Describe the leak that happens otherwise.',
        'The independent variant removed charge spread. What did that change in the evaluation?',
    ],
    'trade-archive': [
        'Which columns did you exclude from the pre-call contract, and why would they inflate performance?',
        'Explain why you chose your model using validation average precision rather than accuracy.',
        'Walk through one error your selected model makes on later rows. What would you try next?',
        'How would you tell a stakeholder what this model can and cannot do?',
    ],
    'split-signal-lab': [
        'Explain why a single linear score cannot solve the sign-disagreement problem and how the hidden layer helps.',
        'Walk through your gradient check. What tolerance did you use and what would a sign error look like?',
        'The independent build swapped ReLU for identity. What happened to held-out performance, and why?',
    ],
    'loom-foundry': [
        'Describe how you chose the checkpoint. Why use validation accuracy rather than the final epoch?',
        'Show one misclassified test image and trace it back to its original row. What does it suggest?',
        'Explain the bug where gradient buffers carry into the next batch and how your training loop prevents it.',
        'Dropout changed in the independent build. What did you hold fixed so the comparison is fair?',
    ],
    'signal-exchange': [
        'How did you verify that serving produces the same scores as offline evaluation?',
        'Walk through the incident drill: what signal showed brightness drift, and what did you roll back to?',
        'Explain how you compute p95 latency over a bounded window and why the window is bounded.',
        'Describe the difference between a client error, a server error, and model drift in your telemetry.',
    ],
    'index-hall': [
        'Compare your keyword and embedding search on Recall@3 and MRR. Where does each one win?',
        'How did you choose the abstention cutoff, and why on validation instead of the holdout?',
        'Show one query where similarity was high but the passage did not answer it. What would you do about it?',
    ],
}


def main():
    chapters = json.loads(CHAPTERS.read_text(encoding='utf8'))
    for chapter in chapters:
        prompts = PROMPTS.get(chapter['id'])
        if prompts and not chapter.get('interview'):
            chapter['interview'] = prompts
    CHAPTERS.write_text(json.dumps(chapters, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
