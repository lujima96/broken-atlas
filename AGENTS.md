# The Broken Atlas

## Product and learning goals

This is a solo, desktop-first Python course for the founder. The beginner route starts at zero. The founder route resumes at 04.b Skyport Courier. Preserve both entries, saved work, and earned credit. Treat broader adoption and community features as deferred unless requested.

Build toward demonstrated industry skills in backend development, AI engineering, and applied ML. Favor work the learner can reproduce locally, explain in an interview, modify independently, and show as a portfolio artifact. Completing the course should provide evidence of those skills. Hiring also depends on the role, market, and interview performance.

Keep the current progression. Each concept has substantive reading, runnable examples, an open-response reasoning check with a revealable explanation, two six-question diagnostic quiz variants with a 5/6 pass, and multiple coding opportunities. Include executable traces and defect-repair decisions. Preserve prior quiz versions, feedback, and passes through quizHistory and earlierQuiz. Required practice includes a fresh problem. A closed-book chapter test comes before the integrated mission. During a test, hide in-app readings, notes, hints, and solutions. A learner can exit and retry immediately. End each chapter with a required independent build from blank Python implementation files. Supply an explicit interface, fixtures, and verification tools for project builds. Passing the build and its self-reviewed explanation unlocks the next region.

Describe observed evidence precisely: build completion, checked requirement changes, and self-reported walkthroughs/help are distinct. Keep portfolio demonstrations and delayed mixed reviews optional and outside chapter gates. Preserve their drafts, schedules, and evidence snapshots in progress backups. Advanced bridge lessons should include smaller editable labs and worked traces before integrated builds.

Write original scenarios and exercises. Keep fantasy framing short and tie it to engineering work. Teach prerequisites before assessing them. Prefer visible tests for boundaries, malformed input, and failure recovery. Provide progressive hints, versioned worked solutions, and independent variants. Record help as context and preserve course credit.

## Repository layout

- `src/content/chapters.json` defines chapters, prerequisite order, readings, quizzes, and chapter tests.
- `src/content/learning.json` supplies bridge lessons, mini-labs, delayed reviews, and portfolio change challenges. Edit `authoring/scripts/diagnostic_items.py` or `learning_resources.py`, then run `learning_revision.py`. The extension generator reapplies this revision while retaining quiz history.
- `src/content/ashen-reach.json` defines quests, starter code, cases, hints, and mission rubrics across the campaign. `src/content/schema.mjs` and `scripts/check-content.mjs` validate the content.
- `src/campaign.ts`, `src/progress.ts`, and `src/App.tsx` derive gates and manage learner state. IndexedDB and a browser storage recovery copy hold local progress.
- `src/ChapterLearning.tsx`, `src/QuestWorkspace.tsx`, and `src/Editor.tsx` render reading, assessment, and CodeMirror workspaces. `src/projectArchive.mjs` exports project files as ZIP.
- `src/runner.ts`, `public/runtime/runner.js`, and `public/runtime/grader.py` run trusted learner Python in a Pyodide worker. Browser-visible checks are learning aids. Server-side isolation and private grading need their own design before public submissions.
- Native-only projects can declare a `project.runReport` for a small local JSON artifact. Supply a reproducible terminal command, native tests, and a standard-library browser review that checks report consistency. Keep the generated report outside starter exports and avoid requesting model weights or datasets in the browser.
- `authoring/solutions/` holds reference solutions. Project solutions use directories with phase suffixes. Practice solutions are revealed only when requested.
- `tests/` covers progression, the actual Python runtime, and project exports.

## Working rules

Reuse existing chapter gates, editor, runner, and progress contracts. Append new regions after their prerequisites. Version changed assessment or task contracts and retain prior feedback and passes where the skills still count. Keep mission prerequisites and next-chapter handoffs current in docs/curriculum-audit.md. Keep Python and optional packages lazy. Use synthetic or public data for examples. Keep credentials and browser learner state out of commits, build artifacts, and deployments.

Run `npm test` and `npm run build` before shipping. Validate a new project both in the browser and from a clean download using its README. Test empty, malformed, and boundary inputs and at least one deliberately broken implementation. Verify prerequisite gating and backward compatibility when touching state. Use the existing owner-only Sites project for approved preview updates. Preserve its audience.

## Curriculum direction

- Foundations through The Instrument Workshop establish Python fluency, CLI workflows, modules, regression tests, typed records, CSV processing, and reproducible environments. The Surveyor’s Trail revisits the validation and running state of 04.b Skyport Courier in a fresh problem.
- The backend portfolio path culminates in The Watchtower. It adds transactional schema upgrades, a Docker deployment with persistent state, health probes, request logs, a Git/CI workflow, and a smoke test over HTTP.
- The Survey Archive produces reproducible point-in-time features from synthetic telemetry. The Forecast Spire turns them into a fitted baseline and held-out evaluation. The Gradient Observatory adds multifeature logistic regression, train-only preprocessing, and training diagnostics. The Trade Archive carries those skills to public data with a pre-call contract, scikit-learn pipelines, and a portfolio walkthrough. The Split Signal Lab introduces a two-layer NumPy model and gradient checks. The Loom Foundry transfers those skills to local CPU PyTorch. The Signal Exchange carries the selected checkpoint into a real local inference API, bounded telemetry, canary checks, and a verified restart on a known-good release.
- The Index Hall compares keyword and pretrained embedding retrieval on one labeled holdout. Keep encoder provenance and the original passage IDs. Use validation for abstention rules and inspect unsupported matches before building an answer generation service.
- Three branch chapters open from their real prerequisites without blocking the main route: The Clockwork Annex (generators, decorators, context managers) after The Instrument Workshop, The Cartographer’s Trial (complexity, hashing, binary search, recursion, graph search) after The Relayworks, and The Freight Exchange (pagination, rate limits, caching, background jobs) after The Service Harbor. Their sources live in `authoring/scripts/interview_lessons.py` and `interview_projects.py`.
- Evaluate readiness through observable work. A learner can start from a specification, finish an artifact, show pass and failure evidence, explain design decisions, and adapt it when requirements change.
