# Curriculum readiness audit

This review follows the Python-zero route through The Index Hall. For each
chapter it compares the readings and practice contracts with the final mission
and the next chapter’s entry skills. The course also keeps the Skyport Courier
resume point. Existing lesson versions, quiz answers, and recorded passes carry
forward.

| Chapter | What you practice before the mission | What you should be able to carry into the next chapter |
| --- | --- | --- |
| The Ember Road | Run a script, read text input, convert integers, trace Boolean branches, and accumulate a filtered total. The mission combines those three decisions in one function. | Exact cutoffs, a running total, and distinguishing printed output from a return value. |
| The Ashen Reach | Follow a cargo trace and compare continue, break, and return. The mission adds a reserve and asks you to account for accepted and rejected parcels. | Validate each input before changing state and separate the stateful loop from a single-item decision. |
| Signal Ridge | Call helpers, return values, read optional dictionary fields, and scan records in order. The mission combines these skills with quota tracking. The independent variant can deduplicate with list membership. | Function decomposition, dictionary defaults, and a reason to use a set when membership is frequent. |
| The Surveyor’s Trail | Trace while loops, calculate and format averages, slice sequences, and pair lists. The mission validates and deduplicates before aggregation. | Structured records, stable encounter order, empty results, and consistent numeric text. |
| The Relayworks | Separate malformed rows from unreadable input, run a CLI, and write parser and regression tests. The mission stitches the modules together and documents a reproducible run. | Modules, paths, exit status, precise file contracts, and failure tests. |
| The Instrument Workshop | Model typed records, parse quoted CSV, preserve valid zeroes, and verify a project in a fresh environment. The mission tests file-level and row-level failures separately. | Validated input, repeatable local setup, and evidence that bad records do not become good data. |
| The Ledger Vault | Create a relational table, query it safely, validate JSON, and choose HTTP statuses. The mission writes a record, handles a bad request, and reopens the same database. | A tested API contract and a durable database to migrate and operate. |
| The Watchtower | Join an empty roster station to readings, migrate a schema by version, log request outcomes, and diagnose readiness. The mission puts these checks around a deployable service. | An operational service concept and a concrete source for the telemetry pipeline. |
| The Survey Archive | Audit missingness, normalize timestamps, deduplicate, filter a DataFrame, and summarize an array. The mission produces validated observations and features before the cutoff. | A feature schema with one beacon and cutoff per row, where zero charge and absent history have different meanings. |
| The Forecast Spire | Define a future label, split with full follow-up, compare a baseline, fit a threshold, and measure precision and recall. The mission reports later results and explains errors. | The evaluation contract for a model that learns several features and outputs a probability. |
| The Gradient Observatory | Trace scores and feature shapes, fit a train-only scaler, compute stable loss, derive one gradient update, and inspect a training curve. The mission compares two fixed alert policies on a fresh test period. | A reusable fit, validation, and test workflow for a public-data project. Carry the regression that detects preprocessing leakage and the ability to explain how error costs affect a decision. |
| The Trade Archive | Set the pre-call feature contract, preserve source order, fit a reusable scikit-learn pipeline, compare ranked scores, and choose a validation policy with a cost or capacity constraint. The mission produces a public-data evaluation and asks the learner to defend one error. | A reproducible applied ML portfolio project and a fixed evaluation protocol that can carry into bigger model families. The review should cover the feature time, a failure you caught, and scenarios that need fresh data. |
| The Split Signal Lab | Trace a two-layer forward pass, derive the ReLU mask and gradients, check derivatives numerically, and fix a loop that measures stale loss. The mission verifies both layers and compares a trained network with a linear model on identical held-out rows. | Batch dimensions, a coherent update, a trustworthy gradient check, and a baseline for judging what autograd and training utilities do in PyTorch. |
| The Loom Foundry | Trace image batches and logits, verify autograd with NumPy, clear gradients, average uneven batches, and choose a checkpoint on validation. Build a confusion matrix before analyzing Fashion-MNIST errors. | A selected CPU checkpoint and an input, preprocessing, and evaluation contract to carry into inference. Demonstrate that a clean reload preserves logits and use a specific held-out mistake in a walkthrough. |
| The Signal Exchange | Validate JSON before inference, compare serving with offline scores, measure p95 and error rates, detect input drift, and practice atomic version changes. The mission restarts a real HTTP service and checks recovery from a preprocessing regression. | A versioned serving project and a short incident walkthrough. Explain which evidence distinguishes raw input drift, an inference failure, and a faulty release. |
| The Index Hall | Build postings, weight rare terms, trace cosine and rank fusion, score partial recall, and choose an abstention cutoff on validation. The mission compares both rankers on labeled holdout passages and checks no-answer failures. | A measured retrieval baseline, stable source IDs for future citations, and concrete examples of similarity without support. |

## What changed after review

- Every chapter has a new mission preparation section with a trace, an
  implementation sequence, or a failure case to practice.
- The worked prediction prompts now use the corresponding runnable examples.
  This fixes mismatches around the courier trace, slicing, zipped values,
  dataclass fields, and missing CSV values.
- Older assessment feedback now links to the specific reading section that
  teaches the missed idea. The content check rejects invalid links and
  mismatched worked examples.
- The Python test suite runs reading examples with their learner-facing inputs
  and package requirements, in addition to checking reference solutions and
  starter failures. Progression tests cover the new chapter’s entry and mission.

## Evidence by audit criterion

**Material sufficiency.** Each of the 38 cycles has a short open-response
checkpoint with a revealable explanation. It follows the runnable worked
example and precedes the quiz. Each cycle also has a scaffolded exercise,
a practice problem, and a required fresh coding problem. Feedback links to the
section that teaches the missed idea. The readings and mission prep show where
the learner should find formulas, example code, terminal steps, or a report
schema before they encounter the corresponding requirement.

**Mastery evidence.** Use the quiz to check recall, tracing, and interpretation.
Use the fresh coding problem to verify application and the closed-book test
to sample every concept in the chapter. The content check now rejects test
variants that omit a cycle and assessments with heavily concentrated answer
positions. Two quiz retakes had seven correct answers in the first slot. Their
display order is now balanced, and stored answers keep their original meaning.
Each integrated mission is followed by a required independent build. The
implementation files start blank and the new specification includes any
interfaces once supplied in starter code. Data, verification tools, and
documentation remain available. A passing independent build, including its
explanation, opens the next region. Existing drafts and previously open
chapters carry forward while the new build evidence is recorded separately.
Project checks run deliberate defects where a test suite itself is a deliverable.
The browser records passing behavior and a learner-confirmed explanation.
Judging a written explanation and independence outside the app takes review.

**Difficulty and transitions.** The opening route moves from runnable scripts
to function stubs and single-file state exercises. A small CLI teaches modules
and testing before the first API. The API then supplies a familiar contract
for migration and deployment. Synthetic point-in-time data introduces one
new concern at a time before threshold fitting and NumPy gradients. The public
capstone practices category encoding, pipeline fitting, and policy selection
separately before the combined project. The neural chapter reuses stable
binary log loss, then practices shapes, gradient paths, and one update before
asking for a full loop. The PyTorch chapter rehearses shape and optimizer
failures in the browser and gives fast, native tensor checks before a full
Fashion-MNIST run. The serving chapter keeps that checkpoint and the backend
HTTP vocabulary, so preprocessing parity, telemetry, and release recovery
arrive as separate problems before the combined incident. The search chapter
reuses collections, dot products, train-validation discipline, and error
analysis. It teaches passage ranking before response generation. A learner
who struggles at a transition can rehearse it with the corresponding worked
example before taking the chapter test.

**Engagement.** The scenario changes the decision the learner is making.
An oversized parcel can block a hatch, missing storage changes readiness,
and a call-capacity limit trades fewer calls for more misses. The checkpoints
ask for a prediction or diagnosis while feedback is still cheap. They can be
revealed on demand and skipped during confident review. Actual enjoyment and
pacing need observation with a first-time learner.

**Career evidence.** The backend project can be reproduced in Docker and
demonstrates migration safety, operational checks, and recovery. The public ML
project can be reproduced on the full UCI file and demonstrates provenance,
leakage regression tests, model comparison, a validation decision, and error
analysis. For a walkthrough, reproduce an artifact from its README, trigger
a documented failure, explain a design choice, and adapt one requirement.
The PyTorch mission adds a trainable public-data classifier, a native optimizer
regression, a checked checkpoint round trip, and a traceable error analysis.
The browser checks the imported report for consistency. The native tests
exercise the actual training and loading behavior. The Signal Exchange then
provides results from real local HTTP, including measured p95, drift on
synthetic traffic, and a verified rollback. The Index Hall adds a reproducible
search comparison, an optional CPU encoder, and an evidence review of one
unsupported query. Grounded answer generation and interview practice remain
part of the longer path.

## First-time learner walkthrough

A fresh learner path starts with The Ember Road. In the opening rehearsal, a
7/10 quiz kept coding locked and linked missed answers to the reading. A
different 10/10 attempt unlocked First Signal. A missing parenthesis pointed
to the first line, a missing period produced a visible mismatch, and treating
typed numbers as text produced `84`. Converting both inputs fixed the
arithmetic. The next reading stayed locked until the fresh function passed.
Chromium also verified hint requests, the jump to the syntax error in the
editor, and recovery of a partial draft after reloading.
The rehearsal continued through the first chapter. Exiting the closed-book
attempt restored the reading and notes. The next attempt offered an equivalent
variant. Passing it opened the integrated mission with references available,
and passing the mission opened The Ashen Reach. Reloading kept that progress.
At a 390px phone viewport the Python-zero entry, reading, and quiz opened
without page-level horizontal overflow.

The first function exposed a separate UI gap. Run previously defined the
function and showed a blank console. **Run example** now calls it on the
visible sample so a learner can see a printed result and `Returned: None`
together. The reading teaches how to replace `pass`, how to read that result,
and why the explanation is needed after the tests. The fresh founder screen
now shows a direct path to Python zero. While inspecting later project briefs,
the review also found references to files that could only be inspected after
export. The workspace now provides a read-only file viewer.
Closing the viewer returns keyboard focus to the control that opened it.

The walkthrough is a solo simulation. Independent observation is still
needed to learn where a beginner needs outside explanations or where the
pacing and story lose them.
