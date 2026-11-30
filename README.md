# The Broken Atlas

The first chapters of a desktop-first Python-to-applied-ML course begin with running a first Python script, printing output, and reading input, then build through values, Boolean decisions, loops, validation, functions, and collections. The founder entry opens at **04.b Skyport Courier** in The Ashen Reach. Choose **Start at Python zero** from the welcome panel or campaign sidebar, or use `/?start=beginner` in a fresh browser to begin with The Ember Road. The founder checkpoint opens The Ashen Reach without awarding credit for The Ember Road.

## Run locally

Requires Python 3.10+, Node.js 20.19+ or 22.12+, and npm for the one-command launcher.

```sh
python3 start.py
```

The launcher installs locked npm dependencies when missing or out of date,
prepares the browser Python runtime, starts the app at `http://127.0.0.1:5173/`,
and opens your browser when ready. Press Ctrl+C to stop it. It works from any
working directory when invoked with the path to `start.py`. First setup needs
internet access for npm packages and the pinned Python runtime packages.

Use `python3 start.py --no-browser` to keep browser opening manual, `--port 5174`
to choose another port, or `--install` to reinstall dependencies. The default
port is fixed so local browser progress keeps the same origin. On Linux, running
the launcher again stops the existing Vite server from this checkout and starts
a fresh one on the same port. It verifies the process owner, working directory,
and Vite entrypoint before stopping anything. An unrelated service or a process
it cannot identify is left running; use `--port` in that case.
The course app needs no separate API or database service. Native lesson projects
are launched separately using the README in their exported ZIP.

Your local course progress saves automatically to **`.atlas-local/progress.json`**
in this checkout, alongside a previous valid copy. The launcher resumes your
latest chapter/step, completed work, quiz results, code drafts, and notes after
shutdown. Existing browser progress at the same origin is migrated automatically;
the newest valid save wins when the browser and file differ. Last edits are also
saved immediately in the browser, including while the local server is offline.
Active closed-book tests end rather than resuming mid-attempt.

The progress folder stays on your computer, is excluded from Git, and is blocked
from normal file serving. Only the app on localhost can use its save endpoint.
Keep `.atlas-local` when moving the checkout, or download a backup in Settings.
To move progress from the hosted Site or another computer, use Settings → Download
backup and Restore from file. The hosted Site continues to use browser storage.

For manual setup and development (Python is not needed for these npm commands):

```sh
npm ci
npm run dev
npm test
npm run build
```

Vite builds a static Site in `dist/`. Setup copies the pinned Pyodide runtime and fetches optional data and ML packages once, verifying their checksums against the Pyodide lock. Python runs in a dedicated worker. The site loads NumPy, pandas, and scikit-learn only as lessons need them. Script tasks use supplied input lines and grade exact console output. Function tasks grade returned values.

**Run example** calls the current function on the first visible sample and shows both printed output and the returned value. In a multi-file mission, **View provided files** opens the read-only starter data, helpers, and configuration from the brief.

## Learning flow

- Read a concept, pass its quiz, and solve the ordered exercises, practice problem, and fresh coding problem. The opening cycle starts with two scripts before a provided function. Each reading quiz has two six-question diagnostic variants, a passing standard of five correct, and immediate retries. Questions include executable traces and defect-repair decisions. Missed questions link to the relevant reading. Earlier quiz passes, drafts, and feedback keep their original version keys; prior attempts remain available for review.
- Pass a chapter test after all required cycles. An active attempt hides in-app references. Exiting or reloading ends the attempt, and a new attempt uses the next equivalent variant.
- Pass the integrated coding mission with its documented tests and explanation rubric. Then complete the independent build from blank Python implementation files. Its specification, data, documentation, and verification tools remain available. Passing that build restores the region and opens the next chapter.
- The hint ladder and worked solutions belong to practice. Optional reviews are available for refreshers. Previously unlocked chapters and earlier drafts remain accessible. A new independent build has its own progress record.
- Reading position, notes, selected quiz answers, attempt results, code, and settings save in IndexedDB with an immediate browser recovery copy. Local development also mirrors progress to `.atlas-local/progress.json` and restores it on startup. Existing coding drafts and evidence keep their quest-version keys. Learners can also export a Python file.
- Settings includes progress backup download and restore, reading text size, and editor font size. Restore validates the file before asking to replace local progress. The Portfolio view collects chapter artifacts and saved interview walkthrough answers. The world map groups all 24 chapters by stage.

Advanced readings now include 16 bridge lessons with worked numerical tables,
runnable traces, and 18 editable mini-labs. Work through these smaller boundaries
before the integrated build: feature shapes, gradients, backpropagation,
convolution, stable attention, adapter size, batch accounting, async ownership,
retry races, model responses, tool budgets, citation integrity, and recovery.
Mini-labs save drafts and check results automatically. Worked answers are
available after making an attempt; these labs do not revoke earned chapter credit.

The **Review** tab contains 11 mixed challenges over earlier chapters. A review
opens after its source independent builds and becomes due after three days or two
later completed chapters. A successful review without reported help schedules
3-, 7-, 14-, then 30-day reminders. A miss or worked answer schedules tomorrow.
Early successful practice preserves the current reminder; recording the same
check twice cannot advance the schedule. Reviews never block the chapter route.

The **Portfolio** separates build completion from a recorded demonstration.
After completing a chapter build, choose **Demonstrate a change** to solve a
fresh checked requirement change, describe a failure case and its connection to
the full project, and disclose help. The saved snapshot includes tested code,
three walkthrough responses, elapsed time including breaks, and help disclosure.
Later draft edits preserve the snapshot. Checks validate the bounded coding
change; the walkthrough and absence of help are self-reported. The app does not
certify unaided mastery or automatically judge the walkthrough’s quality.

## Python fluency

The Surveyor’s Trail follows Signal Ridge. It covers `while` and loop progress, floats and division, slicing, `enumerate`, tuples, sets, `zip`, comprehensions, and shallow copies. The Courier’s Return Survey builds on the validation and running state from **04.b Skyport Courier**. It applies those skills to two aligned data sheets, duplicate handling, and decimal summaries. The independent variant changes which reading to keep.

## Relay Report CLI

The Relayworks opens after The Surveyor’s Trail. Its readings and exercises cover text parsing, file I/O, modules, shell arguments, and regression tests. The chapter mission includes editable Python modules, a learner-written `unittest` suite, a README, and a bundled sample. Its independent variant changes the duplicate-reading policy.

Use **Download project ZIP** in the mission workspace to export the current files. Extract the ZIP, open the project directory in a terminal, and follow the README. Standard Python 3.10+ is sufficient. The sample command is `python relay_report.py samples/readings.csv`. The suite command is `python -m unittest -v`.

## Gauge Audit

The Instrument Workshop follows The Relayworks. It covers independent instance state, type hints, `dataclasses`, `csv`, `io.StringIO`, `venv`, and `pip`. The mission exports a typed CSV audit CLI. Its test suite must distinguish missing readings from valid zeroes and catch a change in duplicate policy. Extract the ZIP and follow its README to run the sample and tests in a fresh virtual environment. The mission uses only the standard library.

## Beacon Ledger API

The Ledger Vault opens after The Instrument Workshop. Build a SQLite-backed service with bound queries, JSON validation, stable response contracts, and integration tests. Browser **Run** sends sample requests to the real Python application without opening a network listener. Browser checks verify that rejected requests leave the database unchanged and that valid readings survive recreating the application.

Download the project ZIP for a local HTTP server and its tests. Run the commands in the project README, restart the server using the same database file, and explain the behavior of one success case and one failure case. The independent variant adds an exact beacon filter.

## Beacon Ledger Release

The Watchtower opens after the Ledger Vault mission. It teaches SQL joins, transactional migration, health probes, structured request logs, Git branches, and continuous integration. Its mission preserves version-zero readings during an upgrade, reports stations with zero observations, and includes a regression test for storage loss. The independent variant counts only stations’ positive-charge readings while still listing every station.

Its project ZIP includes a Dockerfile, pinned Python dependencies, a GitHub Actions workflow, and a smoke script for a running service. Follow the exported README to build and start a Gunicorn container on a Docker-capable machine you control, re-create the container with the same data volume, and record the health and persistence results. Browser checks exercise the application and its migration. The terminal exercise verifies the packaged service over HTTP.

For a portfolio walkthrough, show a preserved legacy row, a readiness failure, and a recovered release. Explain how you tested the upgrade and how you would roll it back.

## Beacon Training Dataset

The Survey Archive follows The Watchtower. Use pandas to audit missing values and select observations by time. Normalize timezone offsets, keep the first valid event per ID, and use NumPy to report window means and population standard deviations. The project exports `clean.csv`, `rejected.csv`, and `features.csv` from bundled synthetic Beacon Ledger data.

Each feature row uses measurements available before its prediction cutoff. The learner writes a regression test that must catch inclusion of a cutoff-time reading. The independent mission changes the lookback from 60 to 120 minutes and keeps the same cutoff. Follow the exported README to run the pipeline and tests in a Python 3.12 environment.

## Beacon Failure Forecast

The Forecast Spire follows The Survey Archive. Label the next 24 hours from a separate outage log, split by time with gaps for crossing labels, and fit a simple threshold from charge readings. Compare the validation-selected rule with an always-healthy baseline on held-out cutoffs. The independent variant raises the cost of a missed outage.

The exported project includes a reproducible 90-day synthetic fixture, a CLI that writes metrics and held-out errors, and a regression test for crossing label horizons. Follow its README to reproduce the evaluation with standard Python 3.12.

The [curriculum readiness audit](docs/curriculum-audit.md) covers each chapter’s mission prerequisites and handoff to the next chapter.

## Beacon Logistic Risk

The Gradient Observatory follows The Forecast Spire. Trace a dot product by hand, fit a scaler on training data, derive the binary log-loss gradient, and train logistic regression with NumPy. Read the loss curve to diagnose a learning rate that overshoots. A validation step sets the alert threshold, and an April holdout compares the result with the frozen charge rule. The previously evaluated March rows are retired.

The downloadable project includes a reproducible 120-day synthetic timeline and writes a loss chart, its CSV values, and a JSON comparison report. The independent variant removes charge spread and repeats the same train-only preprocessing and evaluation protocol. Follow the project README to run both variants in Python 3.12 with pinned NumPy.

## Before the Call

The Trade Archive follows The Gradient Observatory. Predict subscription before outreach on the UCI Bank Marketing dataset. Compare a prior baseline, logistic regression, and a shallow decision tree with train-only scikit-learn pipelines. Choose using validation average precision and explain a fixed call policy on later source rows. The independent version adds a validation call-capacity constraint.

The browser runs the models on 412 published sample rows. The exported project downloads the full source by checksum and reports on all 41,188 entries. Use its report and error slices in a walkthrough of the leakage test, fit and split choices, and limits of the evaluation. [UCI dataset and license](https://doi.org/10.24432/C5K306)

## Relay Fault Network

The Split Signal Lab follows The Trade Archive. Trace two affine transformations and a ReLU across a batch, derive the backward pass from cached values, compare it with numerical slopes, and repair a stale loss trace. The mission trains a seeded NumPy network on a synthetic signal-disagreement problem, checks every parameter gradient, and compares the network and a linear baseline on the same held-out rows.

The ZIP contains the fixture, tests, report helpers, and setup directions for Python 3.12. It exports the fitted parameters, a loss chart and its underlying values, and a comparison report. The independent build changes ReLU to identity so you can demonstrate what the activation contributed while holding the rest of the experiment fixed.

## Loom Signal Classifier

The Loom Foundry follows The Split Signal Lab. Trace image-batch shapes, check a tiny PyTorch model’s autograd result against independently computed NumPy gradients, and fix a loop whose gradient buffers carry into the next batch. Practice selecting a checkpoint and reading a multiclass confusion matrix.

Download the mission ZIP and follow its README with Python 3.12 and the pinned CPU dependencies. The project trains a linear baseline and a two-layer classifier from initialized weights, selects checkpoints using validation accuracy, and evaluates both reloaded models on all 10,000 official Fashion-MNIST test images. It produces two checkpoints, an error CSV, and a report. Import `results/run-report.json` to review the report’s consistency and submit your explanation in the browser. The browser keeps the imported report in the learner’s local progress. The weights stay on your computer for the next project.

The independent build adds dropout while keeping the split and training schedule fixed. Use the provided image-inspection command to trace a specific mistake back to its original test row. [Fashion-MNIST source and license](https://github.com/zalandoresearch/fashion-mnist)

## Release the Loom Classifier

The Signal Exchange follows The Loom Foundry. Reuse the selected `mlp.pt` in a native Python service. Verify training-to-serving parity, validate JSON, and report liveness separately from model readiness. Track recent p95 handler latency, client and server failures, and raw input brightness.

The exported project includes a Dockerfile and an operator CLI. The local incident drill measures real loopback HTTP requests, triggers synthetic brightness drift, and rolls back a release that changes scores on a fixed probe. It restarts on the known-good model and confirms those scores return. The browser reviews the generated incident report. The independent build changes the measurement window, alert threshold, and preprocessing regression.

## Atlas Field Manual Search

The Index Hall follows The Signal Exchange. Build an inverted index and a weighted keyword baseline. Compare it with cosine search over pretrained all-MiniLM-L6-v2 embeddings on the same held-out questions. Report Recall@3, mean reciprocal rank, and false accepts using a cutoff chosen on validation. The independent variant combines both rank lists with reciprocal rank fusion.

The project ZIP runs in the browser and with standard Python 3.12. It includes 19 original passages, 24 labeled questions, and compact frozen embeddings. The project writes ranked results, metrics, and a CSV of misses. A separate optional CPU encoder can regenerate the vectors and search for a question you write, using the pinned model and no account or API key. [Encoder source and license](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)

## Beyond retrieval

Five chapters complete the authored path after The Index Hall:

| Chapter | Artifact and evidence |
| --- | --- |
| The Service Harbor | FastAPI, strict input validation, ownership, async PostgreSQL transactions, concurrent idempotent writes, pytest, Ruff, and mypy. Native checks prove persistence across application restarts. |
| The Model Workshop | A prior/linear/boosted-tree comparison with temporal cross-validation and train-only preprocessing. A CPU lab checks CNN training, transformer shape, and frozen-base adapter updates. An optional pinned pretrained BERT exercise demonstrates real LoRA adaptation. |
| The Prompt Forge | A bounded Responses API transport and tool dispatcher with deterministic refusal, truncation, malformed-output, unknown-tool, and budget tests. A separate explicit live command uses server environment credentials. |
| The Answer Citadel | Cited answers over the existing manual, quotation validation, abstention, supported coverage, false accepts, and citation precision. The independent build requires two distinct supporting sources. |
| The Launch Spire | One service combines PostgreSQL, a fitted risk model, retrieval, cited answers, and a detected/recovered model regression. Its Dockerfile, remote smoke command, and cloud runbook support an operator-run deployment. |

Each has two reading cycles, two six-question diagnostic quiz variants per cycle, scaffolded
exercises, fresh coding problems, an eight-question chapter test, an integrated
mission, a blank independent build, and interview prompts. The course has 55
cycles and 137 versioned quests. Reports reviewed in the browser are consistency
checks and learning aids, rather than private attestations of native execution.

Normal tests make no paid model calls and provision no cloud resources. Native
synthetic experiments, deterministic provider replays, live provider evaluations,
and remote deployment results have different evidence labels. Citation quote
integrity alone does not establish semantic support. Small synthetic fixtures
demonstrate mechanics rather than broad real-world model quality.

## Branch chapters: Python depth, algorithms, and backend scale

Three chapters branch off the main route at the point where their prerequisites
are taught. They do not block later chapters, so the main route and its saved
progress are unchanged. Each one follows the full chapter pattern and ends in a
standard-library project that runs in the browser and from a clean ZIP.

| Chapter | Opens after | Artifact and evidence |
| --- | --- | --- |
| The Clockwork Annex | The Instrument Workshop | Iterators, generators, decorators, and context managers. The Instrument Pipeline streams readings lazily, retries a flaky uplink with a `functools.wraps` decorator, and rolls back a failed batch with a transaction context manager. Contract tests prove the stages never read past what they need. |
| The Cartographer’s Trial | The Relayworks | Big-O analysis, hashing, binary search, recursion, stacks, queues, heaps, BFS, and Dijkstra, practiced as interview problems. The Relay Route Planner validates a link file and compares fewest-hop and cheapest routes without recursion. The independent build closes a tower. |
| The Freight Exchange | The Service Harbor | Keyset pagination with opaque cursors, token-bucket rate limiting with Retry-After, TTL caching with invalidation, and a background job queue with retries, dead letters, and idempotent redelivery. The independent build pages by a composite key. |

These projects use in-process stand-ins and an injected clock. Their READMEs
explain where a multi-worker deployment needs shared storage such as Redis or
PostgreSQL.

To check all thirteen practice/independent project ZIPs, use Python 3.12 with the
exported native requirements and CPU PyTorch. Set `ATLAS_TEST_DATABASE_URL` to a
**disposable** PostgreSQL database, then run:

```sh
python scripts/check-native-projects.py
```

The CI native-projects job runs that same check. It extracts actual ZIPs, runs
their documented commands, and generates required reports from native checks.
The separate optional pretrained-model download, paid live calls, and cloud
provisioning are excluded from routine CI.

## Author a chapter

Edit [the chapter map and assessments](src/content/chapters.json) and [the coding contracts](src/content/ashen-reach.json). Each chapter defines a prerequisite, ordered cycles, equivalent quiz and test variants, an integrated mission, and the region restoration effect. Reference solutions in `authoring/solutions/` are checked against the actual Pyodide grader. The test suite also checks the progression rules. Increment content versions when changing a passing contract.

The browser receives the local questions, answers, and visible cases. Closed-book attempts hide references within the app. Server-held assessment, accounts, and progress sync remain deferred for this solo course.

For the five extension chapters, edit the authoring sources in
`authoring/scripts/extension_lessons.py` and the project modules, then run
`python3 authoring/scripts/course_extension.py`. The generator owns only its
five chapter IDs and reapplies the learning revision while preserving earlier
assessment histories. Edit diagnostic questions and bridge/review/demonstration
resources in `authoring/scripts/diagnostic_items.py` and `learning_resources.py`,
then run `python3 authoring/scripts/learning_revision.py`. The reviewed one-time feedback
repair is recorded separately in `authoring/scripts/feedback-repairs.json`.
