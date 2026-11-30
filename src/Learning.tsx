import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Check, ChevronDown, CircleX, FlaskConical, Lightbulb, MapPin, Minus, RadioTower, Route, Target } from 'lucide-react'
import type { CodingQuest, Question, Quest, Task } from './content'
import type { Phase, QuestRecord } from './progress'
import type { Diagnostic, ExecutionResult } from './runner'

export function Rich({ text }: { text: string }) {
  return <>{text.split('`').map((part, index) => index % 2 ? <code key={index}>{part}</code> : part)}</>
}

export function Choice({ question, onCorrect }: { question: Question; onCorrect?: () => void }) {
  const [choice, setChoice] = useState<number | null>(null)
  const [checked, setChecked] = useState(false)
  const correct = checked && choice === question.answer

  return <form className="choice" onSubmit={event => {
    event.preventDefault()
    setChecked(true)
    if (choice === question.answer) onCorrect?.()
  }}>
    <fieldset>
      <legend><Rich text={question.prompt} /></legend>
      {question.choices.map((option, index) => <label key={option} className={choice === index ? 'selected' : ''}>
        <input type="radio" name="answer" checked={choice === index} onChange={() => { setChoice(index); setChecked(false) }} />
        <span><Rich text={option} /></span>
      </label>)}
    </fieldset>
    <button className="button subtle" disabled={choice === null || correct}>Check answer</button>
    {checked && <p className={correct ? 'answer correct' : 'answer'} role="status">
      <Rich text={correct ? question.feedback : 'Trace the values or decisions again, then try another answer.'} />
    </p>}
  </form>
}

export function Brief({ task, mission }: { task: Task; mission: boolean }) {
  const sample = task.cases[0]
  return <div className="brief-body">
    <section>
      <h3><Target size={15} /> Objective</h3>
      <p><Rich text={task.objective} /></p>
    </section>
    <section>
      <h3>Requirements</h3>
      <ul className="requirements">{task.rules.map(rule => <li key={rule}><Rich text={rule} /></li>)}</ul>
    </section>
    <section>
      <h3>Example</h3>
      <pre className="example"><span className="example-comment">{'# Input'}</span>{'\n'}{caseInput(task, sample)}{'\n\n'}<span className="example-comment">{'# Expected'}</span>{'\n'}<span className="example-value">{sample.project ? caseExpected(sample) : task.entry ? pythonValue(sample.expected) : String(sample.expected).trimEnd()}</span></pre>
      {task.entry && <p>Run example calls your function with these inputs. The console shows any printed output and the returned value.</p>}
      {!task.entry && sample.stdin?.length ? <p>Run uses these sample input lines. Each test supplies its own input.</p> : null}
    </section>
    {!mission && <p className="feedback-note">Pass the tests, then answer the explanation question to complete this step.</p>}
    {mission && <section className="coding-rubric">
      <h3>Passing rubric</h3>
      <ul className="requirements">
        <li>Pass all {task.cases.length} visible checks, including the boundary cases.</li>
        <li>Answer the reasoning question correctly.</li>
        {task.reflectionPrompt && <li><Rich text={task.reflectionPrompt} /></li>}
      </ul>
    </section>}
  </div>
}

export function pythonValue(value: unknown): string {
  if (value === null) return 'None'
  if (typeof value === 'boolean') return value ? 'True' : 'False'
  if (Array.isArray(value)) return `[${value.map(pythonValue).join(', ')}]`
  if (typeof value === 'object') return `{${Object.entries(value).map(([key, val]) => `${JSON.stringify(key)}: ${pythonValue(val)}`).join(', ')}}`
  return JSON.stringify(value) ?? ''
}

function commandText(filename: string, argv: string[]) {
  return ['python', filename, ...argv.map(arg => /\s/.test(arg) ? JSON.stringify(arg) : arg)].join(' ')
}

function caseExpected(test: Task['cases'][number]) {
  if (test.project?.type === 'command') {
    const expected = test.expected as { stdout: string; stderr: string; status: number }
    const lines = [`Exit status ${expected.status}`]
    if (expected.stdout) lines.push(expected.stdout.trimEnd())
    if (expected.stderr) lines.push(`stderr\n${expected.stderr.trimEnd()}`)
    return lines.join('\n')
  }
  if (test.project?.type === 'http') return JSON.stringify(test.expected, null, 2)
  return test.project ? String(test.expected) : pythonValue(test.expected)
}

function caseInput(task: Task, test: Task['cases'][number]) {
  if (test.project?.type === 'command') {
    const fixtures = Object.entries(test.project.fixtures ?? {}).map(([file, text]) => `${file}\n${text || '(empty file)'}`)
    return [commandText(task.filename, test.project.argv), ...fixtures].join('\n\n')
  }
  if (test.project?.type === 'http') return test.project.requests.map(request => {
    const body = request.raw ?? (request.body === undefined ? undefined : JSON.stringify(request.body))
    const payload = body === undefined ? '' : '\n' + body
    return `${request.reopen ? 'Reopen the service\n' : ''}${request.method} ${request.path}${payload}`
  }).join('\n\n')
  if (test.project?.type === 'unittest') return `python -m unittest -v ${test.project.module}`
  if (test.project?.type === 'readme') return test.project.lines.join('\n')
  if (!task.entry) return test.stdin?.length ? test.stdin.join('\n') : 'No input'
  return `${test.invoke ?? task.entry}(${(test.args ?? []).map(pythonValue).join(', ')})`
}

export function DiagnosticView({ diagnostic, jump }: { diagnostic: Diagnostic; jump: (line: number, file?: string) => void }) {
  return <div className="diagnostic">
    {diagnostic.line && <button className="text-button" onClick={() => jump(diagnostic.line!, diagnostic.file)}>{diagnostic.file ? `Go to ${diagnostic.file}, line ${diagnostic.line}` : `Go to line ${diagnostic.line}`}</button>}
    <pre>{diagnostic.message}</pre>
    <p>{diagnostic.clue}</p>
    {diagnostic.raw && <details><summary>Raw traceback</summary><pre>{diagnostic.raw}</pre></details>}
  </div>
}

export function Tests({ task, result, busy, jump }: { task: Task; result: ExecutionResult | null; busy: boolean; jump: (line: number, file?: string) => void }) {
  const container = useRef<HTMLDivElement>(null)
  const passed = result?.cases.filter(item => item.status === 'pass').length ?? 0
  const firstFailure = result?.cases.findIndex(item => item.status !== 'pass') ?? -1
  useEffect(() => {
    container.current?.querySelector<HTMLDetailsElement>('details[data-first-failure=true]')?.setAttribute('open', '')
  }, [result])
  return <div className="feedback-body tests" aria-busy={busy} ref={container}>
    <div className="test-summary"><span>Visible tests</span><strong>{passed} / {task.cases.length} passed</strong></div>
    <div className="test-progress" aria-hidden="true"><span style={{ width: `${passed / task.cases.length * 100}%` }} /></div>
    <div className="test-list">
      {task.cases.map((test, index) => {
        const item = result?.cases[index]
        const status = item?.status === 'pass' ? 'Passed' : item?.status === 'error' ? 'Error' : item?.status === 'fail' ? 'Failed' : 'Not run'
        const Icon = item?.status === 'pass' ? Check : item ? CircleX : Minus
        return <details className={'test-case ' + (item?.status ?? '')} key={test.name} data-first-failure={index === firstFailure} open={index === firstFailure ? true : undefined}>
          <summary><span className="test-icon"><Icon size={13} /></span><span className="test-name">{test.name}<small>{status}</small></span><ChevronDown size={13} className="test-chevron" /></summary>
          <div className="test-detail">
            <dl><dt>Input</dt><dd>{caseInput(task, test)}</dd>
              <dt>{test.project?.type === 'http' ? 'Expected responses' : task.entry || test.project ? 'Expected' : 'Expected output'}</dt><dd>{caseExpected(test)}</dd>
              {item?.actual !== undefined && <><dt>Actual</dt><dd>{item.actual}</dd></>}
            </dl>
            {item?.detail && <pre className="case-detail">{item.detail}</pre>}
            {item?.diagnostic && <DiagnosticView diagnostic={item.diagnostic} jump={jump} />}
          </div>
        </details>
      })}
    </div>
    {result?.diagnostic && <DiagnosticView diagnostic={result.diagnostic} jump={jump} />}
    {!result && <div className="test-empty"><FlaskConical size={19} /><p>Run the tests to see how your code handles each case.</p></div>}
    {result && !result.diagnostic && passed < task.cases.length && <p className="feedback-note">Open a case to compare its input, expected value, and actual result.</p>}
    {result && passed === task.cases.length && <p className="feedback-note success"><Check size={15} /> All visible tests passed. Continue to the explanation.</p>}
    <div className="sr-only" role="status">{busy ? 'Running visible tests.' : result ? `${passed} of ${task.cases.length} visible tests passed.` : ''}</div>
  </div>
}

export function Hints({ quest, phase, record, onHint, onSolution }: { quest: CodingQuest; phase: Phase; record: QuestRecord; onHint: () => void; onSolution: () => void }) {
  const count = record.hints ?? 0
  if (phase === 'transfer') return <div className="feedback-body"><p className="feedback-note">This variant is an independent attempt. You can return to practice whenever you need guidance.</p></div>
  return <div className="feedback-body hints-body">
    <div className="feedback-intro"><Lightbulb size={20} /><h3>Hints</h3></div>
    <p>Reveal one clue at a time, then try your code again.</p>
    {quest.hints.slice(0, count).map((hint, index) => <section className="hint" key={hint}><h4>{['Diagnostic question', 'Concept clue', 'Partial pseudocode'][index]}</h4><p><Rich text={hint} /></p></section>)}
    {count < 3 && <button className="button subtle" onClick={onHint}>{count === 0 ? 'Reveal first hint' : 'Reveal next hint'}</button>}
    {count === 3 && <button className="button subtle" onClick={onSolution}>View worked solution</button>}
  </div>
}

export function WorldEffect({ quest, record, children, restored = Boolean(record.completedAt),
  pending = 'Finish the quest and its explanation to restore this location.' }: {
  quest: Quest; record: QuestRecord; children?: ReactNode; restored?: boolean; pending?: string
}) {
  return <div className="feedback-body world-body">
    <div className={'world-card ' + (restored ? 'restored' : '')}>
      <div className="location-pin"><MapPin size={20} /></div>
      <h3>{quest.location}</h3>
    </div>
    <div className="world-status"><RadioTower size={16} /><strong>{restored ? 'Restored' : 'Awaiting restoration'}</strong></div>
    <p>{restored ? quest.effect : pending}</p>
    {record.independentAt && <p className="success"><Check size={15} /> Independent mastery recorded</p>}
    {children}
  </div>
}

export function Delve({ quest, record, onFinish }: { quest: Extract<Quest, {kind:'delve'}>; record: QuestRecord; onFinish: (round: number) => void }) {
  const [index, setIndex] = useState(0)
  const [passed, setPassed] = useState(false)
  const [round, setRound] = useState(record.delveRound ?? 0)
  const [finished, setFinished] = useState(false)
  const roundSize = 4
  const completed = index + 1 >= roundSize
  const questionIndex = (round * roundSize + index) % quest.questions.length
  return <section className="panel delve">
    <div className="panel-heading"><Route size={17} /><h2>Trace the records</h2></div>
    <div className="delve-content">
      <p><Rich text={quest.concept} /></p>
      {finished ? <div>
        <h3>Review complete</h3>
        <p>You can replay with another set of questions whenever you like.</p>
        <button className="button primary" onClick={() => { setRound(round + 1); setIndex(0); setPassed(false); setFinished(false) }}>Replay delve</button>
      </div> : <>
        <div className="micro">Trace {index + 1} of {roundSize}</div>
        <Choice key={questionIndex} question={quest.questions[questionIndex]} onCorrect={() => setPassed(true)} />
        {passed && <button className="button primary" onClick={() => {
          if (completed) { onFinish(round + 1); setFinished(true) }
          else { setIndex(index + 1); setPassed(false) }
        }}>{completed ? 'Finish delve' : 'Next trace'}</button>}
      </>}
    </div>
  </section>
}
