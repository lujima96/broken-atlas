# Curriculum readiness audit

This review follows the Python-zero route through The Gradient Observatory. For each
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

This is a review of the authored path and executable examples. It gives concrete
readiness checks for the current missions. A first-time learner walkthrough
would add evidence about pacing and whether the explanations are clear without
outside help.
