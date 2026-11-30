"""Reproducible learning revision. Preserve every previous quiz contract and key.

Run directly after editing; course_extension.py also applies this revision.
Learning resources are authored in learning_resources.py and diagnostic_items.py.
"""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def polish(quiz, cycle):
    for variant in quiz['variants']:
        for question in variant:
            if question['prompt'] == 'What does softmax normalize attention scores into?':
                question['prompt'] = 'What must the softmax attention weights sum to?'
                question['feedback'] = 'Softmax converts scores to nonnegative mixture weights whose sum is one.'
                question['topic'] = 'Attention is a learned weighted lookup'
    return quiz


def apply(chapters, previous=None):
    from diagnostic_items import ITEMS
    previous_cycles = {cy['quest']: cy for ch in (previous or chapters) for cy in ch['cycles']}
    for chapter in chapters:
        for cycle in chapter['cycles']:
            old = previous_cycles.get(cycle['quest'], cycle)
            if old['quiz'].get('format') == 'diagnostic':
                cycle['quiz'] = polish(copy.deepcopy(old['quiz']), cycle)
                cycle['quizHistory'] = copy.deepcopy(old.get('quizHistory', []))
                if old.get('earlierQuiz'):
                    cycle['earlierQuiz'] = copy.deepcopy(old['earlierQuiz'])
                continue
            original = copy.deepcopy(cycle['quiz'])
            history = copy.deepcopy(old.get('quizHistory', []))
            history.append(original)
            variants = []
            spec = ITEMS[cycle['quest']]
            for vi, source in enumerate(original['variants']):
                # Keep four complementary questions; replace two with a trace and defect diagnosis.
                def quality(q):
                    return (4 if q.get('code') else 0) + sum(word in q['prompt'].lower() for word in
                        ['why', 'fails', 'failure', 'which change', 'what happens', 'boundary', 'which result', 'given'])
                selected = []
                topics = set()
                ranked = sorted(enumerate(source), key=lambda pair: (-quality(pair[1]), pair[0]))
                for _, q in ranked:
                    if q['topic'] not in topics and len(selected) < 4:
                        selected.append(copy.deepcopy(q)); topics.add(q['topic'])
                for _, q in ranked:
                    if len(selected) == 4: break
                    if q not in selected: selected.append(copy.deepcopy(q))
                for kind in ['trace', 'repair']:
                    item = spec[kind][vi]
                    prompt, code, correct, wrong, feedback = item
                    choices = [correct, *wrong]
                    selected.append(dict(prompt=f"{cycle['reading']['title']} · {prompt}", code=code,
                        choices=choices, answer=0, feedback=feedback, reference=cycle['quest'],
                        topic=cycle['reading']['sections'][spec['section']]['title']))
                # Balance display positions without changing answer indices or archived feedback.
                for qi, q in enumerate(selected):
                    order = [i for i in range(len(q['choices'])) if i != q['answer']]
                    order.insert((qi + vi) % len(q['choices']), q['answer'])
                    q['choiceOrder'] = order
                variants.append(selected)
            cycle['quizHistory'] = history
            cycle['quiz'] = dict(version=max(a.get('version', 1) for a in [original, *history]) + 1,
                                 format='diagnostic', minimum=5, variants=variants)
            polish(cycle['quiz'], cycle)
    return chapters


def main():
    from learning_resources import resources
    path = ROOT / 'src/content/chapters.json'
    chapters = apply(json.loads(path.read_text()))
    path.write_text(json.dumps(chapters, indent=2, ensure_ascii=False) + '\n')
    (ROOT / 'src/content/learning.json').write_text(json.dumps(resources(chapters), indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
