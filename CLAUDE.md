@AGENTS.md

# Working on The Broken Atlas

This course is for the founder’s own learning. Keep the 04.b Skyport Courier resume point, the zero-experience beginner path, and all existing progress. The user wants credible job preparation for backend development and applied AI/ML. Build practical skills and portfolio evidence, and describe hiring outcomes accurately.

## Where to work

Use `src/content/chapters.json` for chapter sequencing and assessments, `src/content/ashen-reach.json` for coding tasks, and `authoring/solutions/` for solutions. Rules are enforced by `src/content/schema.mjs` and `scripts/check-content.mjs`. Progress lives in `src/campaign.ts` and `src/progress.ts`. The browser workspace and worker are in `src/QuestWorkspace.tsx` and `public/runtime/`.

## How to extend a chapter

Start with the competency and an artifact the learner can run. Teach its prerequisites through substantial readings and small runnable examples. Keep the two ten-question quizzes, staged practice, fresh problem, closed-book chapter test, and integrated mission. Assess correctness and edge cases, then require a brief explanation and independent change. Preserve stable content IDs and version new scoring contracts.

Keep Pyodide off the UI thread and load optional packages only for lessons that need them. Use real Python behavior in checks and standard terminal commands for exported projects. Make learner projects runnable from the README and verify them from a fresh ZIP extraction. Run `npm test` and `npm run build` before updating the private preview, and keep that preview owner-only.

## Continuing the course

The main route ends at The Launch Spire; three branch chapters come from `authoring/scripts/interview_lessons.py` and `interview_projects.py`. For extension lessons and projects, edit the sources in `authoring/scripts/extension_lessons.py` and the `*_project.py` modules, then regenerate with `python3 authoring/scripts/course_extension.py`. Consult `docs/curriculum-audit.md` for chapter handoffs, completion evidence, and operator-run exercises. Keep replay, native synthetic, live provider, and remote deployment evidence labeled separately. Verify native exports with `scripts/check-native-projects.py` against disposable PostgreSQL before changing their passing contracts.
