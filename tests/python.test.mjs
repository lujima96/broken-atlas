import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { before, test } from 'node:test'
import { loadPyodide } from 'pyodide'

const file = url => readFile(new URL(url, import.meta.url), 'utf8')
const curriculum = JSON.parse(await file('../src/content/ashen-reach.json'))
let pyodide
let grade

before(async () => {
  pyodide = await loadPyodide()
  pyodide.runPython(await file('../public/runtime/grader.py'))
  grade = pyodide.globals.get('grade')
})

const submit = (task, code, mode = 'test', files) => JSON.parse(grade(JSON.stringify({ ...task, code, mode, files })))

async function projectSolution(quest, phase, task) {
  const filenames = [task.filename, ...Object.keys(task.project.files)]
  return Object.fromEntries(await Promise.all(filenames.map(async name =>
    [name, await file(`../authoring/solutions/${quest.id}-${phase}/${name}`)],
  )))
}

for (const quest of curriculum.filter(quest => quest.kind !== 'delve')) {
  for (const [phase, task] of (quest.kind === 'exercise' ? [['practice', quest.task]] : [['practice', quest.task], ['transfer', quest.transfer]])) {
    test(`${quest.title} / ${phase}`, async () => {
      const files = task.project ? await projectSolution(quest, phase, task) : undefined
      const solution = files ? files[task.filename] : await file(`../authoring/solutions/${quest.id}-${phase}.py`)
      const result = submit(task, solution, 'test', files)
      assert.equal(result.diagnostic, undefined)
      assert.equal(result.cases.length, task.cases.length)
      assert.deepEqual(result.cases.map(item => item.status), task.cases.map(() => 'pass'),
        JSON.stringify(result.cases.filter(item => item.status !== 'pass')))
      const starterFiles = task.project ? { [task.filename]: task.starter, ...task.project.files } : undefined
      assert.ok(submit(task, task.starter, 'test', starterFiles).cases.some(item => item.status !== 'pass'))
    })
  }
}

const courier = curriculum.find(quest => quest.id === 'skyport-courier').task

test('syntax and runtime diagnostics point to learner lines', () => {
  const syntax = submit(courier, 'def load_courier(weights, capacity)\n    pass')
  assert.equal(syntax.diagnostic.line, 1)
  assert.match(syntax.diagnostic.message, /SyntaxError/)
  const runtime = submit(courier, 'def load_courier(weights, capacity):\n    return unknown')
  assert.equal(runtime.cases[0].diagnostic.line, 2)
  assert.match(runtime.cases[0].diagnostic.raw, /courier.py/)
})

test('visible failures show actual values', () => {
  const result = submit(courier, 'def load_courier(weights, capacity):\n    return [42]')
  assert.equal(result.cases[0].actual, '[42]')
  assert.equal(result.cases[0].status, 'fail')
})

test('tests start with fresh learner globals for each case', () => {
  const task = { entry: 'f', filename: 'test.py', cases: [{ args: [], expected: 1 }, { args: [], expected: 1 }] }
  const result = submit(task, 'count = 0\ndef f():\n    global count\n    count += 1\n    return count')
  assert.deepEqual(result.cases.map(item => item.status), ['pass', 'pass'])
})

test('Run captures Python stdout', () => {
  const lines = []
  pyodide.setStdout({ batched: line => lines.push(line) })
  assert.deepEqual(submit(courier, 'print(2 + 3)', 'run'), { cases: [] })
  assert.deepEqual(lines, ['5'])
})

test('script tests provide fresh input and grade exact console output', async () => {
  const register = curriculum.find(quest => quest.id === 'read-the-register').task
  const solution = await file('../authoring/solutions/read-the-register-practice.py')
  assert.deepEqual(submit(register, solution).cases.map(item => item.status), ['pass', 'pass', 'pass'])
  const mistake = submit(register, 'print(input() + input())')
  assert.equal(mistake.cases[0].actual, "'84\\n'")
  assert.equal(mistake.cases[0].status, 'fail')
  const extraRead = submit(register, 'input()\ninput()\ninput()')
  assert.equal(extraRead.cases[0].diagnostic.line, 3)
  assert.match(extraRead.cases[0].diagnostic.clue, /already read every supplied line/)
})

const relay = curriculum.find(quest => quest.id === 'relay-report-cli')

test('project Run matches the documented sample and preserves stderr and exit status', async () => {
  const task = relay.task
  const files = await projectSolution(relay, 'practice', task)
  const sample = submit(task, task.starter, 'run', files)
  assert.deepEqual({ stdout: sample.stdout, stderr: sample.stderr, status: sample.status }, task.cases[0].expected)

  const missing = submit({ ...task, project: { ...task.project, argv: ['missing.csv'] } }, task.starter, 'run', files)
  assert.equal(missing.status, 1)
  assert.equal(missing.stdout, '')
  assert.equal(missing.stderr, 'error: cannot read input file\n')
})

test('project diagnostics identify the edited module and later runs reload its source', async () => {
  const task = relay.task
  const files = await projectSolution(relay, 'practice', task)
  const broken = submit(task, task.starter, 'run', { ...files, 'readings.py': 'def load_readings(lines)\n    return {}, 0' })
  assert.equal(broken.diagnostic.file, 'readings.py')
  assert.equal(broken.diagnostic.line, 1)

  const repaired = submit(task, task.starter, 'run', files)
  assert.equal(repaired.status, 0)
  const changed = submit(task, task.starter, 'run', {
    ...files, 'readings.py': 'def load_readings(lines):\n    return {"New": 7}, 0',
  })
  assert.equal(changed.stdout, 'New: 7\nInvalid rows: 0\n')
  assert.equal(submit(task, task.starter, 'run', files).stdout, repaired.stdout)
})

test('a green but ineffective learner test suite cannot pass the project', async () => {
  const task = relay.task
  const files = await projectSolution(relay, 'practice', task)
  const result = submit(task, task.starter, 'test', {
    ...files,
    'test_readings.py': 'import unittest\nclass AlwaysGreen(unittest.TestCase):\n    def test_trivial(self):\n        self.assertTrue(True)\n',
  })
  const defects = task.cases.flatMap((item, index) => item.project.defect ? [result.cases[index].status] : [])
  assert.deepEqual(defects, ['fail', 'fail'])
})
