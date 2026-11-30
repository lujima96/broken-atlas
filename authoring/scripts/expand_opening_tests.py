"""Expand the three opening chapter tests from four to six questions.

The earlier four-question test is kept as `earlierTest`, so recorded passes
still count. New attempts are stored under the versioned test key. Every
question with code is executed here and its printed result is checked against
the stated answer before the content file is written.
"""
import contextlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHAPTERS = ROOT / 'src/content/chapters.json'


def q(reference, topic, prompt, choices, answer, feedback, code=None, check=None):
    item = {'reference': reference, 'topic': topic, 'prompt': prompt, 'choices': choices, 'answer': answer, 'feedback': feedback}
    if code:
        item['code'] = code
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            scope = {}
            exec(code, scope)
        actual = out.getvalue().strip() if check is None else repr(eval(check, scope))
        assert actual == choices[answer], (prompt, actual, choices[answer])
    return item


ADDITIONS = {
    'ember-road': [
        [
            q('ember-ledger', 'Read input and display output', 'Two input lines were converted with `int`. What does this program print for 4 and 6?',
              ['10', '46', '24'], 0, 'Both lines are converted with `int`, so `+` adds numbers.',
              'a = int("4")\nb = int("6")\nprint(a + b)'),
            q('supply-watch', 'Generate a sequence with range', 'Which numbers does `print(*range(3))` display?',
              ['0 1 2 3', '1 2 3', '0 1 2'], 2, '`range(3)` starts at 0 and stops before 3.',
              'print(*range(3))'),
        ],
        [
            q('ember-ledger', 'Do arithmetic on numbers', 'What does floor division print for 7 and 2?',
              ['3.5', '3', '4'], 1, '`//` is floor division, so 7 // 2 keeps only the whole part.',
              'print(7 // 2)'),
            q('beacon-rules', 'Indent the work that belongs to a branch', 'Which lines appear when level is 2 and only one line is indented under the `if`?',
              ['low\ndone', 'done', 'low'], 1, 'Only the indented line belongs to the branch. `done` is outside it and always runs.',
              'level = 2\nif level > 5:\n    print("low")\nprint("done")'),
        ],
    ],
    'ashen-reach': [
        [
            q('skyport-courier', 'Protect reserved resources', 'With capacity 10 and a reserve of 2, what does `room` hold after the loop?',
              ['0', '3', '1'], 2, 'Room starts at 8. It accepts 4 and 3, then skips 6 because it no longer fits.',
              'room = 10 - 2\nfor weight in [4, 3, 6]:\n    if weight > room:\n        continue\n    room -= weight', 'room'),
            q('skyport-courier', 'Separate validation from capacity', 'Which input should be rejected before any capacity check?',
              ['A weight of 0', 'A weight equal to the remaining room', 'The final weight in the list'], 0,
              'A non-positive weight is invalid cargo whatever room remains. Validation comes first.'),
        ],
        [
            q('skyport-courier', 'Trace the state one candidate at a time', 'Which weights end up in `accepted` with room for 5?',
              ['[1, 2]', '[1, 2, 4]', '[1]'], 0, 'After accepting 1 and 2, used is 3. Adding 4 would exceed 5, so it is skipped.',
              'used = 0\naccepted = []\nfor weight in [1, 2, 4]:\n    if used + weight > 5:\n        continue\n    accepted.append(weight)\n    used += weight\nprint(accepted)'),
            q('skyport-courier', 'Mission prep · trace accepted and rejected cargo', 'A run accepts 3 parcels and rejects 2. How many parcels did it receive?',
              ['3', '1', '5'], 2, 'Every candidate is either accepted or rejected, so the two counts add up to the input size.'),
        ],
    ],
    'signal-ridge': [
        [
            q('signal-functions', 'Split responsibilities in a useful place', 'Which split gives a helper one clear job?',
              ['A helper that both reads input and prints a report', 'A helper that decides whether one reading is valid', 'A helper that changes a global total'], 1,
              'A small decision on one value is easy to test and reuse. Input, output, and shared state belong to the caller.'),
            q('storehouse-records', 'Build a new result without changing the input', 'What are `values` and `large` after the comprehension?',
              ['[3, 1] [3]', '[3] [3]', '[3, 1] [3, 1]'], 0, 'The comprehension builds a new list, so `values` keeps both items.',
              'values = [3, 1]\nlarge = [v for v in values if v > 2]\nprint(values, large)'),
        ],
        [
            q('signal-functions', 'Define a function, then call it', 'What does `print(double(3))` show when the body has no `return`?',
              ['None', '6', '3'], 0, 'The function prints nothing and has no `return`, so the call evaluates to `None`.',
              'def double(n):\n    n * 2\n\nprint(double(3))'),
            q('storehouse-records', 'Choose a list for order and a dictionary for named fields', 'Which site does `records[0]["site"]` give?',
              ['ridge', 'north', 'None'], 1, 'The list keeps order and each dictionary names its fields. `records[0]` is the first record.',
              'records = [{"site": "north"}, {"site": "ridge"}]\nprint(records[0]["site"])'),
        ],
    ],
}


def main():
    chapters = json.loads(CHAPTERS.read_text(encoding='utf8'))
    for chapter in chapters:
        added = ADDITIONS.get(chapter['id'])
        if not added or 'earlierTest' in chapter:
            continue
        earlier = chapter['test']
        chapter['earlierTest'] = earlier
        variants = [variant + extra for variant, extra in zip(earlier['variants'], added, strict=True)]
        rebuilt = {'version': 2, 'minimum': 5, 'variants': variants}
        ordered = {}
        for key, value in chapter.items():
            ordered[key] = rebuilt if key == 'test' else value
            if key == 'test':
                ordered['earlierTest'] = earlier
        chapter.clear()
        chapter.update(ordered)
    CHAPTERS.write_text(json.dumps(chapters, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
