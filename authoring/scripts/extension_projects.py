"""Package executable mission contracts, templates, and versioned solutions."""
import ast
import copy
import json
from pathlib import Path
from course_extension import question
import harbor_project
import model_project
import forge_project
import grounding_project
import capstone_project
from interview_projects import clockwork_project, route_project, gateway_project

ROOT=Path(__file__).resolve().parents[2]
PROJECTS={
    'service-harbor':('harbor-ledger','Harbor Ledger',harbor_project),
    'model-workshop':('atlas-model-search','Atlas Model Search',model_project),
    'prompt-forge':('atlas-prompt-assistant','Atlas Prompt Assistant',forge_project),
    'answer-citadel':('atlas-cited-answers','Cited Atlas Answers',grounding_project),
    'launch-spire':('atlas-operations-capstone','Atlas Operations Capstone',capstone_project),
    'clockwork-annex':('instrument-pipeline','Instrument Pipeline',clockwork_project),
    'cartographers-trial':('relay-route-planner','Relay Route Planner',route_project),
    'freight-exchange':('freight-gateway','Freight Gateway',gateway_project),
}


def starter(source):
    tree=ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
            node.body=[ast.Raise(exc=ast.Call(func=ast.Name(id='NotImplementedError',ctx=ast.Load()),args=[ast.Constant('Implement the build contract.')],keywords=[]),cause=None)]
    return ast.unparse(tree)+'\n'


def task(id,variant,module):
    content=module.project(variant)
    assets=content['assets']
    core=content['core']
    filename='verify.py'
    files={name:('' if variant=='transfer' else starter(source)) for name,source in core.items()}
    files['test_regression.py']='' if variant=='transfer' else 'import unittest\n\nclass Regression(unittest.TestCase):\n    def test_required_boundary(self):\n        self.fail("Write the regression described in build-contract.md")\n'
    files['README.md']=content['readme']
    cases=[dict(name='Run the integrated project verification',project=dict(type='command',argv=[]),
                expected=dict(stdout=content['output'],stderr='',status=0)),
           dict(name='Verify the visible implementation contract',project=dict(type='unittest',module='contract_tests'),expected='passes'),
           dict(name='Run your regression suite',project=dict(type='unittest',module='test_regression'),expected='passes'),
           dict(name='Your regression catches the deliberately broken implementation',
                project=dict(type='unittest',module='test_regression',defect=content['defect']),expected='catches defect'),
           dict(name='Document the clean setup commands',project=dict(type='readme',lines=['python verify.py','python -m unittest -v contract_tests test_regression']),expected='documented')]
    result=dict(filename=filename,starter=content['runner'],objective='Build the project from its explicit interface and verify its success and failure cases.',
        rules=['Read build-contract.md in View provided files before editing.',
               'Use the README commands from a fresh ZIP extraction. Keep credentials and generated evidence out of source control.',
               'Write the required regression so it passes your implementation and fails the supplied defect.',
               'Explain one success, one failure, and the independent change using observed results.'],
        cases=cases,project=dict(archive=id+('-independent' if variant=='transfer' else ''),files=files,assets=assets,argv=[]),
        explanation=question('Which evidence demonstrates completion of this project?',
            'A reproducible artifact, meaningful failure checks, and an explanation of the design tradeoff.',
            ['A green log line without its command or inputs.','A copied reference solution without independent verification.'],
            'Completion connects source, the explicit contract, observed checks, and an independent change.'),
        reflectionPrompt='Describe one boundary or failure test, the behavior you observed, and a design tradeoff. For the independent build, explain what changed and which regression proves it.')
    if variant=='transfer':
        result['independentFiles']=[*core,'test_regression.py']
    if content.get('packages'):
        result['packages']=content['packages']
    if content.get('report'):
        result['project']['runReport']={'filename':'run-report.json','command':content['command']}
    directory=ROOT/f'authoring/solutions/{id}-{variant}'
    directory.mkdir(exist_ok=True)
    for name,source in {filename:content['runner'],**core,'test_regression.py':content['regression'],'README.md':content['readme']}.items():
        (directory/name).write_text(source)
    if content.get('report'):
        # Reference fixtures exercise the browser review contract. Native checks
        # are also run from a clean extraction; these files are never starter assets.
        (directory/'run-report.json').write_text(json.dumps(content['report'],indent=2)+'\n')
    return result


def project_mission(chapter):
    id,title,module=PROJECTS[chapter['id']]
    practice=task(id,'practice',module)
    independent=task(id,'transfer',module)
    return dict(id=id,chapter_id=chapter['id'],number='Mission',version=1,kind='boss',title=title,
        competency=chapter['summary'],story='Finish a reproducible engineering artifact, then build its changed contract independently.',
        effect=chapter['effect'],location=chapter['title'],task=practice,transfer=independent,
        hints=['Read the interface and run one provided check before implementing.',
               'Separate boundary validation from computation and external I/O.',
               'Use a failing regression to locate the smallest broken contract.'],
        concept=chapter['summary'],example=dict(code=chapter['cycles'][0]['reading']['run'],note='The chapter examples establish the project prerequisites.'),
        prediction=question('What should happen when a required release check fails?', 'Keep the failure visible and repair the contract before recording completion.',
            ['Delete the check and keep the same claim.','Report success because another check passed.'],
            'An incomplete prerequisite remains part of the project evidence.'))
