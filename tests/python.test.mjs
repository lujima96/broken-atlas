import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { before, test } from 'node:test'
import { loadPyodide } from 'pyodide'

const file = url => readFile(new URL(url, import.meta.url), 'utf8')
const curriculum = JSON.parse(await file('../src/content/ashen-reach.json'))
const chapters = JSON.parse(await file('../src/content/chapters.json'))
const learning = JSON.parse(await file('../src/content/learning.json'))
let pyodide
let grade

before(async () => {
  pyodide = await loadPyodide({ packageCacheDir: fileURLToPath(new URL('../public/runtime/python/', import.meta.url)) })
  await pyodide.loadPackage('sqlite3')
  pyodide.runPython(await file('../public/runtime/grader.py'))
  grade = pyodide.globals.get('grade')
})

const submit = (task, code, mode = 'test', files) => JSON.parse(grade(JSON.stringify({ ...task, code, mode, files })))

async function projectSolution(quest, phase, task) {
  const filenames = [task.filename, ...Object.keys(task.project.files),
    ...(task.project.runReport ? [task.project.runReport.filename] : [])]
  return Object.fromEntries(await Promise.all(filenames.map(async name =>
    [name, await file(`../authoring/solutions/${quest.id}-${phase}/${name}`)],
  )))
}

for (const quest of curriculum.filter(quest => quest.kind !== 'delve')) {
  for (const [phase, task] of (quest.kind === 'exercise' ? [['practice', quest.task]] : [['practice', quest.task], ['transfer', quest.transfer]])) {
    test(`${quest.title} / ${phase}`, async () => {
      if (task.packages?.length) await pyodide.loadPackage(task.packages)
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

test('bridge labs, delayed reviews, and fresh change requests execute their actual contracts', () => {
  const challenges = [...Object.values(learning.lessons).flatMap(lesson => lesson.labs),
    ...learning.reviews, ...Object.values(learning.demonstrations)]
  for (const challenge of challenges) {
    const { task, solution } = challenge
    const result = submit(task, solution)
    assert.equal(result.diagnostic, undefined, challenge.title)
    assert.ok(result.cases.length === task.cases.length && result.cases.every(item => item.status === 'pass'),
      `${challenge.title}: ${JSON.stringify(result.cases)}`)
    for (const broken of [task.starter, `def ${task.entry}(*args):\n    return 0\n`]) {
      assert.ok(submit(task, broken).cases.some(item => item.status !== 'pass'), `Ineffective challenge: ${challenge.title}`)
    }
  }
  for (const lesson of Object.values(learning.lessons)) for (const section of lesson.sections) {
    if (section.example) assert.equal(submit({ filename: 'main.py' }, section.example.code, 'run').diagnostic, undefined, section.title)
  }
  const lines = []
  pyodide.setStdout({ batched: line => lines.push(line) })
  for (const chapter of chapters) for (const cycle of chapter.cycles) for (const variant of cycle.quiz.variants) {
    lines.length = 0
    const trace = variant.find(question => question.prompt.includes('Trace case'))
    const result = submit({ filename: 'main.py' }, trace.code, 'run')
    assert.equal(result.diagnostic, undefined, trace.prompt)
    assert.equal(lines.join('\n').trim(), trace.choices[trace.answer], trace.prompt)
  }
})

test('numeric tolerance is explicit and never equates booleans with numbers', () => {
  const task = {filename:'main.py',entry:'answer',starter:'',cases:[{name:'number',args:[],expected:1}]}
  assert.equal(submit(task,'def answer():\n    return 1.0').cases[0].status,'fail')
  assert.equal(submit({...task,numericTolerance:1e-9},'def answer():\n    return 1.0').cases[0].status,'pass')
  assert.equal(submit({...task,numericTolerance:1e-9},'def answer():\n    return True').cases[0].status,'fail')
  assert.equal(submit({...task,numericTolerance:1e-9},'def answer():\n    return 1.1').cases[0].status,'fail')
})

test('the CPU mission needs the right local report with internally consistent held-out results', async () => {
  const quest = curriculum.find(quest => quest.id === 'loom-signal-classifier')
  const task = quest.task
  const files = await projectSolution(quest, 'practice', task)
  const filename = task.project.runReport.filename
  const check = evidence => submit(task, task.starter, 'test', { ...files, [filename]: evidence }).cases[0]

  assert.match(check(undefined).detail, /import its run-report.json/)
  assert.equal(check('{').status, 'fail')
  const independent = await projectSolution(quest, 'transfer', quest.transfer)
  assert.match(check(independent[filename]).detail, /wrong variant/)
  const inconsistent = JSON.parse(files[filename])
  inconsistent.models.linear.test.correct = 0
  assert.match(check(JSON.stringify(inconsistent)).detail, /accuracy must match the confusion matrix/)
})

test('the release report needs an observed input shift and verified rollback scores', async () => {
  const quest = curriculum.find(quest => quest.id === 'release-loom-classifier')
  const task = quest.task
  const files = await projectSolution(quest, 'practice', task)
  const filename = task.project.runReport.filename
  const check = report => submit(task, task.starter, 'test', { ...files, [filename]: JSON.stringify(report) }).cases[0]

  const report = JSON.parse(files[filename])
  const missingShift = { ...report, shifted: { ...report.shifted, drift: { ...report.shifted.drift, status: 'steady' } } }
  assert.match(check(missingShift).detail, /shifted alert must agree/)
  const falseRecovery = { ...report, rollback: { ...report.rollback, canary_delta: 0.01 } }
  assert.match(check(falseRecovery).detail, /prove its original scores returned/)
})

test('the independent local builds require a report from the current build contract', async () => {
  for (const id of ['loom-signal-classifier', 'release-loom-classifier']) {
    const quest = curriculum.find(item => item.id === id)
    const task = quest.transfer
    const files = await projectSolution(quest, 'transfer', task)
    const file = task.project.runReport.filename
    const previousReport = JSON.parse(files[file])
    delete previousReport.independent_build
    const result = submit(task, task.starter, 'test', { ...files, [file]: JSON.stringify(previousReport) })
    assert.match(result.cases[0].detail, /current independent build ZIP/)
  }
})

test('chapter reading examples run with the same Python packages and inputs as the browser', async () => {
  pyodide.setStdout({ batched() {} })
  for (const chapter of chapters) {
    for (const cycle of chapter.cycles) {
      const { task } = curriculum.find(quest => quest.id === cycle.quest)
      const needed = task.packages?.filter(name => !Object.hasOwn(pyodide.loadedPackages, name))
      if (needed?.length) await pyodide.loadPackage(needed)
      const examples = [...cycle.reading.sections.flatMap(section => section.example ? [section.example] : []),
        { code: cycle.reading.run }]
      for (const { code, input } of examples) {
        const result = submit({ ...task, input }, code, 'run')
        assert.equal(result.diagnostic, undefined, `${chapter.id}/${cycle.quest}: ${result.diagnostic?.message}`)
      }
    }
  }
})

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

test('Run example shows both printed output and the first function case’s return value', () => {
  const task = curriculum.find(quest => quest.id === 'ember-ledger').task
  const code = 'def count_fuel(stored_text, delivered):\n    print(int(stored_text) + delivered)'
  const lines = []
  pyodide.setStdout({ batched: line => lines.push(line) })
  assert.deepEqual(submit({ ...task, sample: true }, code, 'run'), { cases: [] })
  assert.deepEqual(lines, ["Example: count_fuel('7', 3)", '10', 'Returned: None'])
  lines.length = 0
  assert.deepEqual(submit({ ...task, sample: true }, code.replace('print(int(stored_text) + delivered)', 'return int(stored_text) + delivered'), 'run'), { cases: [] })
  assert.deepEqual(lines, ["Example: count_fuel('7', 3)", 'Returned: 10'])
  assert.equal(submit({ ...task, sample: true }, code.replace('print(int(stored_text) + delivered)', 'return missing'), 'run').diagnostic.line, 2)
  lines.length = 0
  assert.deepEqual(submit(task, code, 'run'), { cases: [] })
  assert.deepEqual(lines, [])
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

const vault = curriculum.find(quest => quest.id === 'beacon-ledger-api')

test('the browser demo exercises the real API and reopens the SQLite database', async () => {
  const task = vault.task
  const files = await projectSolution(vault, 'practice', task)
  const result = submit(task, task.starter, 'run', files)
  assert.equal(result.diagnostic, undefined)
  assert.match(result.stdout, /POST \/readings → 201/)
  assert.match(result.stdout, /GET \/readings → 200/)
  assert.match(result.stdout, /"readings": \[\{"id": 1, "beacon": "East", "charge": 0\}\]/)
})

test('HTTP cases reject a JSON body served with the wrong media type', async () => {
  const task = vault.task
  const files = await projectSolution(vault, 'practice', task)
  files['api.py'] = files['api.py'].replace('application/json', 'text/plain')
  const result = submit({ ...task, cases: [task.cases[0]] }, task.starter, 'test', files)
  assert.equal(result.cases[0].status, 'fail')
  assert.match(result.cases[0].actual, /text\/plain/)
})

test('recreating the app rejects a persistence claim backed only by module globals', async () => {
  const task = vault.task
  const files = await projectSolution(vault, 'practice', task)
  files['store.py'] = `readings = []
def init_db(path):
    pass
def add_reading(path, beacon, charge):
    row = {"id": len(readings) + 1, "beacon": beacon, "charge": charge}
    readings.append(row)
    return row
def list_readings(path, beacon=None):
    return readings
def count_by_beacon(path):
    return []
`
  const result = submit({ ...task, cases: [task.cases[1]] }, task.starter, 'test', files)
  assert.equal(result.cases[0].status, 'fail')
  assert.match(result.cases[0].actual, /"readings": \[\]/)
})
