"""Author the post-retrieval course using explicit question and task contracts.

Run after editing extension_lessons.py or the project templates. Existing chapter
and quest IDs are retained. This script only replaces the IDs it owns.
"""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def question(prompt, correct, wrong, feedback, position=0, **extra):
    choices = list(wrong)
    choices.insert(position % (len(choices) + 1), correct)
    assert len(choices) == len(set(choices))
    assert feedback not in choices
    return dict(prompt=prompt, choices=choices, answer=position % len(choices), feedback=feedback, **extra)


def assessment(facts, reference, topic, prefix=''):
    return dict(minimum=8, variants=[[
        question(prefix + fact[variant], fact[2], fact[3:5], fact[5], index + variant,
                 reference=reference, topic=topic)
        for index, fact in enumerate(facts)
    ] for variant in range(2)])


def function_task(spec):
    name, signature, objective, rules, cases, solution = spec
    return dict(filename='main.py', entry=name, starter=f'def {signature}:\n    pass\n',
                objective=objective, rules=rules,
                cases=[dict(name=label, args=args, expected=expected) for label, args, expected in cases],
                explanation=question('Which result demonstrates this contract?', 'The boundary and failure cases agree with the specified behavior.',
                    ['The code runs on one happy-path input.', 'Every invalid input is silently accepted.'],
                    'A useful implementation handles the explicit contract, including its failure behavior.'))


def write_solution(id, phase, spec):
    (ROOT / f'authoring/solutions/{id}-{phase}.py').write_text(spec[-1])


def build_cycle(chapter, number, spec):
    id = spec['id']
    meta = dict(id=id, chapter_id=chapter['id'], number=number, version=1,
                title=spec['title'], competency=spec['summary'], story=spec['story'],
                effect=spec['effect'], location=chapter['title'])
    task = function_task(spec['practice'])
    task['explanation'] = question(*spec['explanation'])
    if spec.get('packages'):
        task['packages'] = spec['packages']
    transfer = function_task(spec['transfer'])
    example = spec['example']
    quest = dict(**meta, kind='quest', task=task, transfer=transfer,
                 hints=spec['hints'], concept=spec['summary'],
                 example=dict(code=example, note=spec['example_note']),
                 prediction=question(*spec['prediction']))
    exercise_id = id + '-exercise'
    exercise = dict(**{**meta, 'id': exercise_id, 'number': 'Exercise', 'title': spec['exercise_title']},
                    kind='exercise', task=function_task(spec['exercise']), hints=spec['hints'])
    for suffix, function in [('practice', spec['practice']), ('transfer', spec['transfer'])]:
        write_solution(id, suffix, function)
    write_solution(exercise_id, 'practice', spec['exercise'])
    sections = spec['sections']
    assert len(spec['facts']) == 10
    cycle = dict(quest=id, reading=dict(title=spec['title'], topic=spec['summary'], sections=sections,
                 run=example, checkpoint=dict(prompt=spec['checkpoint'][0], reasoning=spec['checkpoint'][1])),
                 quiz=assessment(spec['facts'], id, sections[0]['title']), exercises=[exercise_id])
    return cycle, [quest, exercise]


def main():
    from extension_lessons import CHAPTERS as EXTENSION
    from interview_lessons import CHAPTERS as INTERVIEW
    CHAPTERS = EXTENSION + INTERVIEW
    from extension_projects import project_mission
    chapters_path = ROOT / 'src/content/chapters.json'
    quests_path = ROOT / 'src/content/ashen-reach.json'
    chapters = json.loads(chapters_path.read_text())
    previous_chapters = copy.deepcopy(chapters)
    quests = json.loads(quests_path.read_text())
    owned = {chapter['id'] for chapter in CHAPTERS}
    chapters = [chapter for chapter in chapters if chapter['id'] not in owned]
    quests = [quest for quest in quests if quest['chapter_id'] not in owned]
    for spec in CHAPTERS:
        chapter = {key: value for key, value in spec.items() if key not in ['lessons', 'test_facts']}
        chapter['version'] = 1
        chapter['cycles'] = []
        for index, lesson in enumerate(spec['lessons']):
            cycle, coding = build_cycle(chapter, f'{len(chapters) + 1:02}.{index + 1}', lesson)
            chapter['cycles'].append(cycle)
            quests.extend(coding)
        tests = [[], []]
        for index, (lesson, facts) in enumerate(zip(spec['lessons'], spec['test_facts'], strict=True)):
            for vi in range(2):
                for qi, fact in enumerate(facts):
                    tests[vi].append(question(fact[vi], fact[2], fact[3:5], fact[5], qi + index + vi,
                        reference=lesson['id'], topic=lesson['sections'][0]['title']))
        chapter['test'] = dict(minimum=6, variants=tests)
        mission = project_mission(chapter)
        chapter['mission'] = mission['id']
        quests.append(mission)
        chapters.append(chapter)
    from learning_revision import apply
    from learning_resources import resources
    chapters = apply(chapters, previous_chapters)
    (ROOT / 'src/content/learning.json').write_text(json.dumps(resources(chapters), indent=2, ensure_ascii=False) + '\n')
    for path, data in [(chapters_path, chapters), (quests_path, quests)]:
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'Authored {len(CHAPTERS)} extension chapters; {len(chapters)} chapters total.')


if __name__ == '__main__':
    main()
