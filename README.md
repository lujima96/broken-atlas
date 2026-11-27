# The Broken Atlas

The Ashen Reach is the first playable region of a Python-to-applied-ML course. The prototype opens at **04.b Skyport Courier** for the founder. Choose **Start at Python zero** in the campaign sidebar to begin with Ember Ledger. A fresh browser can also open `/?start=beginner`.

## Run locally

Requires Node.js 20.19+ or 22.12+ and npm.

```sh
npm ci
npm run dev
npm test
npm run build
```

Vite serves the app. The build outputs a static Site in `dist/`. The build scripts copy the pinned Pyodide files from the installed package. The browser loads them on demand for coding quests, without a separate Python install. The initial Python download includes the WebAssembly runtime and standard library.

## Learning flow

- Five Python quests cover values and conversion, conditions, loops, validation and state, and decomposition with functions. The storehouse delve rotates through list, dictionary, and state traces. Relay at Dawn is a cumulative boss.
- Visible tests run locally in a dedicated worker. A practice completion requires passing the cases and answering its explanation. It restores a location and makes the next quest available. A fresh variant asks for a different implementation and records independent mastery separately.
- The hints ladder is authored. A learner can explicitly reveal a worked solution after the third hint and still demonstrate mastery later.
- The latest code, quest version, hints, recent attempt summaries, map effects, and settings are saved on the current browser. IndexedDB stores the record with a recovery copy in browser storage. The editor can export a Python file.

## Author a quest

Edit [the region curriculum](src/content/ashen-reach.json). Each coding quest has a practice contract, a fresh variant, deterministic cases, and short explanation checks. Its version is part of the draft and progress key. Add reference implementations in `authoring/solutions/` and run `npm test`. The test suite exercises every reference solution in the same Pyodide runtime and grader used by the browser. Practice solutions are lazy-loaded when explicitly revealed. Transfer reference files are used by the test suite.

Visible checks and explanation choices are delivered to the browser. This prototype is intended for trusted, self-authored code and provides local learning feedback. Server-held assessment, accounts, synchronization, later course stages, and managed training compute are future milestones.
