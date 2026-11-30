"""Restore the 728 reviewed explanation/distractor swaps from the 2026-11 audit.

The positions are an explicit reviewed table, not a linguistic heuristic. The
fingerprints prevent applying this one-time repair to already edited questions.
Correct-answer indices and earned credit stay unchanged.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    path = ROOT / 'src/content/chapters.json'
    chapters = json.loads(path.read_text())
    repair = json.loads(Path(__file__).with_name('feedback-repairs.json').read_text())
    questions = []
    for chapter in chapters:
        assessments = [(cycle['quest'], cycle['quiz']) for cycle in chapter['cycles']]
        assessments.append(('test', chapter['test']))
        for name, assessment in assessments:
            for vi, variant in enumerate(assessment['variants']):
                for qi, question in enumerate(variant):
                    key = f"{chapter['id']}|{name}|{vi}|{qi}"
                    if key in repair['positions']:
                        questions.append((key, question))

    def fingerprint():
        values = [(key, q['choices'], q['answer'], q['feedback']) for key, q in questions]
        return hashlib.sha256(json.dumps(values, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

    if fingerprint() == repair['after']:
        print('All 728 feedback repairs are already applied.')
        return
    if fingerprint() != repair['before']:
        raise ValueError('Questions changed since this repair was reviewed; refusing to guess.')
    for key, question in questions:
        index = repair['positions'][key]
        assert index != question['answer']
        question['choices'][index], question['feedback'] = question['feedback'], question['choices'][index]
    assert fingerprint() == repair['after']
    path.write_text(json.dumps(chapters, indent=2, ensure_ascii=False) + '\n')
    print('Restored 728 explanations without changing correct-answer indices.')


if __name__ == '__main__':
    main()
