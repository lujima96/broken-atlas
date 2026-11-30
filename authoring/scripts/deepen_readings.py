"""Add a worked trace to the shortest concept readings.

Each new section explains one step slowly and ends with a runnable example.
Examples are executed here before the content file is written. The section is
inserted before any mission prep section, so quiz and test references keep
their existing section titles.
"""
import contextlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHAPTERS = ROOT / 'src/content/chapters.json'

SECTIONS = {
    'signal-functions': ('Worked trace · follow one value through two calls', """Read a call from the inside out. In `report(9, 2)`, Python first binds `strength` to 9 and `noise` to 2 inside `report`. The first line of `report` calls `net(strength, noise)`. That call creates its own names, `a` and `b`, which hold 9 and 2. `net` returns 7, and that number replaces the whole expression `net(strength, noise)` back in `report`.

Now `report` compares 7 with 5 and returns `True`. Notice what never happens: `net` does not print, and `report` does not look at `a` or `b`. Each function sees only its parameters and the values handed back to it. That is why you can test `net` alone with a few arguments and trust it inside `report`.

When a result looks wrong, write a small table with one row per call: the arguments, the local names, and the returned value. The first row whose returned value disagrees with your expectation is where the bug lives. Printing inside a helper is useful while you trace, but remove it once the return value is right. The caller and the tests only see what is returned.""",
        'def net(a, b):\n    return a - b\n\ndef report(strength, noise):\n    value = net(strength, noise)\n    return value >= 5\n\nprint(net(9, 2))\nprint(report(9, 2))\nprint(report(6, 2))\n',
        '7\nTrue\nFalse'),
    'instrument-registry': ('Worked trace · two instances, two lists', """Run the example and compare the two registries. Each call to `Registry("north")` creates a new object and runs `__init__` with `self` bound to that object. The line `self.readings = []` makes a fresh list and stores it on that one instance. When `north.add(4)` runs, `self` is `north`, so only the north list grows.

The broken version puts `readings = []` at class scope. There is only one such list, created when Python reads the class body. Both instances find it through the class, so adding to one appears in the other. The bug shows up only when you create a second instance, which is why a test needs two objects to catch it.

A dataclass needs the same care. `field(default_factory=list)` calls `list()` once per instance. Writing `readings: list[int] = []` is rejected by `dataclass` for exactly this reason. In a code review, ask where each mutable value is created and who else can reach it.""",
        'class Registry:\n    def __init__(self, site):\n        self.site = site\n        self.readings = []\n\n    def add(self, value):\n        self.readings.append(value)\n\nclass SharedRegistry:\n    readings = []\n\n    def add(self, value):\n        self.readings.append(value)\n\nnorth, south = Registry("north"), Registry("south")\nnorth.add(4)\nprint(north.readings, south.readings)\n\na, b = SharedRegistry(), SharedRegistry()\na.add(4)\nprint(a.readings, b.readings)\n',
        '[4] []\n[4] [4]'),
    'split-outage-history': ('Worked trace · label one row and decide its period', """Take one feature row at cutoff hour 30 for beacon B, with outages for B at hours 41 and 60. The label window is [30, 54). Hour 41 falls inside, so the label is 1. Hour 60 is outside and does not matter for this row. An outage for another beacon at hour 35 also does not matter, because labels join on beacon as well as time.

Now place the row. Suppose validation starts at hour 48. The cutoff 30 is before 48, so the row looks like training. But its label window ends at 54, after the boundary. Part of the answer comes from the validation period, so the row is dropped into the gap. A row at cutoff 24 has a window ending exactly at 48. The interval excludes its right end, so that row is safe to keep.

Write these three numbers for any row you doubt: cutoff, label end, and the next boundary. Keep the row only when the label end is at or before that boundary. Count dropped rows, since a large gap can shrink a small dataset more than expected.""",
        'HORIZON = 24\nVALIDATION_START = 48\noutages = {"B": [41, 60], "C": [35]}\n\ndef label(beacon, cutoff):\n    return int(any(cutoff <= hour < cutoff + HORIZON for hour in outages.get(beacon, [])))\n\nfor cutoff in [24, 30]:\n    end = cutoff + HORIZON\n    keep = end <= VALIDATION_START\n    print(cutoff, label("B", cutoff), end, "train" if keep else "gap")\n',
        '24 1 48 train\n30 1 54 gap'),
    'fit-training-scaler': ('Worked trace · fit on three rows, transform a fourth', """Training charges are 2, 4, and a blank. Fit uses only the present values: the center is 3 and the population standard deviation is 1. The blank is stored as `np.nan`, and the missing flag for that row is 1.

Transform each training row with `(value - 3) / 1`. The value 2 becomes -1 and 4 becomes 1. The blank is replaced by the center 3 before scaling, so it becomes 0, and the flag still records that it was missing. A later validation row with charge 7 becomes 4. That large number is expected. It tells the model this value lies far outside the training range, and nothing about validation changed the ruler.

If you refit on validation, the center would move toward 7 and the same row would look ordinary. That is leakage in a small form. The model would be judged on data that was quietly reshaped by its own evaluation set. Keep the fitted center and scale next to the weights, and print them whenever a result surprises you.""",
        'import numpy as np\n\ntrain = np.array([2.0, 4.0, np.nan])\ncenter = np.nanmean(train)\nscale = np.nanstd(train) or 1.0\n\ndef transform(values):\n    missing = np.isnan(values).astype(int)\n    filled = np.where(np.isnan(values), center, values)\n    return (filled - center) / scale, missing\n\nprint(center, scale)\nprint(*transform(train))\nprint(*transform(np.array([7.0])))\n',
        None),
    'order-campaign-splits': ('Worked trace · cut ten rows by source order', """With 10 rows, the boundaries are `3 * 10 // 5 = 6` and `4 * 10 // 5 = 8`. Rows 0 through 5 train the model, rows 6 and 7 choose the model and call threshold, and rows 8 and 9 stay closed until the end. Integer division matters for sizes that do not divide evenly. With 11 rows the boundaries are 6 and 8, and the test set gets three rows.

Before you fit, write down the positive count in each slice. If the validation slice has no positives, average precision is undefined and the selection step will fail. The bank data is ordered by time, so the positive rate changes across slices. That change is part of what the evaluation measures and should be reported, not smoothed away.

Shuffling would mix later campaigns into training. A model could then learn patterns that were not available on the call date, such as a seasonal rate, and look better than it will be in practice. When an interviewer asks how you avoided leakage, name the decision time, the excluded columns, and the order-preserving split.""",
        'labels = [0, 1, 0, 0, 1, 0, 1, 0, 0, 1]\nn = len(labels)\nfirst, second = 3 * n // 5, 4 * n // 5\nparts = {"train": labels[:first], "validation": labels[first:second], "test": labels[second:]}\nfor name, part in parts.items():\n    print(name, len(part), sum(part))\n',
        'train 6 2\nvalidation 2 1\ntest 2 1'),
    'fit-mixed-type-pipeline': ('Worked trace · what fit and transform each learn', """Picture a training frame with job values `admin` and `blue-collar` and a numeric column with values 1, 3, and a blank. `fit` on the encoder stores the two job names in sorted order. `fit` on the imputer stores the median 2. The scaler then fits a center and scale on the imputed values. Nothing about later rows is stored.

At validation, a row with job `student` arrives. With `handle_unknown="ignore"` its two job columns are both 0, so the model treats it like an unseen category instead of crashing. A blank numeric value becomes the training median 2 and its indicator column is 1.

You can check this yourself in the example. It prints `categories_` and `statistics_` after fitting. These attributes end in an underscore because fit created them. If you call `fit` again on another frame, they are replaced, which is why each experiment gets its own pipeline object. When a score changes after a refactor, compare these learned attributes before you suspect the model.""",
        'import numpy as np\nimport pandas as pd\nfrom sklearn.impute import SimpleImputer\nfrom sklearn.preprocessing import OneHotEncoder\n\ntrain = pd.DataFrame({"job": ["admin", "blue-collar", "admin"], "previous": [1.0, 3.0, np.nan]})\nencoder = OneHotEncoder(handle_unknown="ignore").fit(train[["job"]])\nimputer = SimpleImputer(strategy="median", add_indicator=True).fit(train[["previous"]])\nprint(list(encoder.categories_[0]), list(imputer.statistics_))\n\nlater = pd.DataFrame({"job": ["student"], "previous": [np.nan]})\nprint(encoder.transform(later[["job"]]).toarray().tolist(), imputer.transform(later[["previous"]]).tolist())\n',
        None),
    'run-the-second-layer': ('Worked trace · one row through both layers', """Follow the row `x = [1, -1]` with `W1 = [[1, -1], [1, 1]]`, `b1 = [0, 0]`, `w2 = [1, 1]`, and `b2 = 0`. The first layer computes one score per hidden unit. Unit 0 takes column 0 of `W1`: 1 × 1 + (-1) × 1 = 0. Unit 1 takes column 1: 1 × (-1) + (-1) × 1 = -2. So `z1 = [0, -2]`.

ReLU clips both values to zero, so `h = [0, 0]`, and the logit is `0 + 0 + b2 = 0`. Now try `x = [1, 1]`. Then `z1 = [2, 0]`, `h = [2, 0]`, and the logit is 2. The output layer sees a different combination of active units for different input regions. That is the extra flexibility a single affine score lacks.

When you implement this with a batch, check shapes at each step: `(n, d) @ (d, h)` for the first layer, `(n, h) @ (h,)` for the output. Print `z1` and `h` for one row whenever a logit surprises you. A wrong axis usually shows up as a shape error or as every row giving the same logit.""",
        'import numpy as np\n\nW1 = np.array([[1, -1], [1, 1]])\nb1 = np.array([0, 0])\nw2 = np.array([1, 1])\nb2 = 0\nX = np.array([[1, -1], [1, 1]])\nZ1 = X @ W1 + b1\nH = np.maximum(0, Z1)\nprint(Z1.tolist())\nprint(H.tolist())\nprint((H @ w2 + b2).tolist())\n',
        '[[0, -2], [2, 0]]\n[[0, 0], [2, 0]]\n[0, 2]'),
    'route-batch-gradients': ('Worked trace · backpropagate one row by hand', """Take one row with `x = [1, 2]`, label `y = 1`, `W1 = [[1, 0], [0, -1]]`, `b1 = [0, 0]`, `w2 = [2, 1]`, and `b2 = 0`. Forward: `z1 = [1, -2]`, `h = [1, 0]`, and the logit is 2. The sigmoid of 2 is about 0.881, so with one row `dlogit = 0.881 - 1 = -0.119`.

Backward, start at the output. `dw2 = h × dlogit = [-0.119, 0]`. The second hidden unit was off, so its weight gets no gradient from this row. `dh = dlogit × w2 = [-0.238, -0.119]`. ReLU then masks with `z1 > 0`, which is `[True, False]`, giving `dz1 = [-0.238, 0]`. Finally `dW1` is the outer product of `x` and `dz1`, so only the first column changes.

Read the zeros as information. A unit that was inactive for every row in a batch receives no update at all. If many units stay inactive, training stalls even though the code is correct. The numerical check in the next section confirms your formulas, and this trace tells you what the numbers mean.""",
        'import numpy as np\n\nx = np.array([1.0, 2.0])\nW1 = np.array([[1.0, 0.0], [0.0, -1.0]])\nw2 = np.array([2.0, 1.0])\nz1 = x @ W1\nh = np.maximum(0, z1)\nlogit = h @ w2\ndlogit = 1 / (1 + np.exp(-logit)) - 1\ndw2 = h * dlogit\ndz1 = dlogit * w2 * (z1 > 0)\ndW1 = np.outer(x, dz1)\nprint(z1.tolist(), h.tolist(), round(float(logit), 3))\nprint((np.round(dw2, 3) + 0.0).tolist())\nprint((np.round(dW1, 3) + 0.0).tolist())\n',
        None),
}


def run(code):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(code, {})
    return out.getvalue().strip()


def main():
    chapters = json.loads(CHAPTERS.read_text(encoding='utf8'))
    for chapter in chapters:
        for cycle in chapter['cycles']:
            spec = SECTIONS.get(cycle['quest'])
            if not spec:
                continue
            title, text, code, expected = spec
            sections = cycle['reading']['sections']
            if any(section['title'] == title for section in sections):
                continue
            try:
                printed = run(code)
            except ModuleNotFoundError as error:
                print(f'skipped local run for {cycle["quest"]}: {error}')
                printed = None
            if expected is not None:
                assert printed == expected, (cycle['quest'], printed)
            elif printed is not None:
                print(f'{cycle["quest"]} prints:\n{printed}')
            prep = next((index for index, section in enumerate(sections) if section['title'].startswith('Mission prep')), len(sections))
            sections.insert(prep, {'title': title, 'text': text, 'example': {'code': code}})
    CHAPTERS.write_text(json.dumps(chapters, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
