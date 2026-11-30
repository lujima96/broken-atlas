"""Verify all extension projects from fresh ZIP extractions.

Requires the documented native requirements, CPU PyTorch, and a disposable
PostgreSQL DSN in ATLAS_TEST_DATABASE_URL. No provider or cloud calls are made.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = ['harbor-ledger', 'atlas-model-search', 'atlas-prompt-assistant',
            'atlas-cited-answers', 'atlas-operations-capstone',
            'instrument-pipeline', 'relay-route-planner', 'freight-gateway']


def run(arguments, directory):
    result = subprocess.run(arguments, cwd=directory, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(f'Command failed in {directory.name}: {arguments[1:]}\n{result.stdout[-2000:]}\n{result.stderr[-5000:]}')
    return result.stdout.strip()


def main():
    if not os.environ.get('ATLAS_TEST_DATABASE_URL'):
        raise ValueError('Set ATLAS_TEST_DATABASE_URL to a disposable PostgreSQL database.')
    for id in PROJECTS:
        for phase in ['practice', 'transfer']:
            with tempfile.TemporaryDirectory(prefix='atlas-export-') as temporary:
                target = Path(temporary) / 'extraction'
                path = run(['node', str(ROOT / 'scripts/export-reference-project.mjs'), id, phase, str(target)], ROOT)
                directory = Path(path)
                assert (target / 'project.zip').is_file()
                assert not (directory / 'run-report.json').exists()
                run([sys.executable, '-m', 'unittest', '-v', 'contract_tests', 'test_regression'], directory)
                if id in ['harbor-ledger', 'atlas-operations-capstone']:
                    run([sys.executable, 'native_check.py', '--out', 'run-report.json'], directory)
                if id == 'atlas-model-search':
                    run([sys.executable, 'architecture_lab.py', '--out', 'run-report.json'], directory)
                run([sys.executable, 'verify.py'], directory)
                if id == 'harbor-ledger':
                    run([sys.executable, '-m', 'pytest', '-q', 'native_tests.py'], directory)
                    run([sys.executable, '-m', 'ruff', 'check', 'policy.py', 'store.py', 'api.py'], directory)
                    run([sys.executable, '-m', 'mypy', '--ignore-missing-imports', 'policy.py', 'store.py', 'api.py'], directory)
                print(f'PASS {id} / {phase}: clean ZIP, contract, regression, native checks', flush=True)
    print(f'Verified all {2 * len(PROJECTS)} extension project exports. No live provider or remote cloud requests were made.')


if __name__ == '__main__':
    main()
