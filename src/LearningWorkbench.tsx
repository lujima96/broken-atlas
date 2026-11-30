import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Editor } from './Editor'
import { Rich, Tests } from './Learning'
import { executePython, type ExecutionResult } from './runner'
import { chapters, learningContentData, quests, type Task } from './content'
import { checksCurrent, finishDemonstration, finishReview, reviewAvailability, type LearningRecord } from './learning'
import type { Progress } from './progress'

export type LearningUpdate = (id: string, change: (record: LearningRecord) => LearningRecord) => void

function Challenge({ id, title, task, record, update, solution }: {
  id: string; title: string; task: Task; record: LearningRecord; update: LearningUpdate; solution?: string
}) {
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<ExecutionResult | null>(null)
  const [error, setError] = useState('')
  const [reveal, setReveal] = useState(false)
  const latest = useRef(record)
  latest.current = record
  const alive = useRef(true)
  const running = useRef(false)
  useEffect(() => { alive.current = true; return () => { alive.current = false } }, [])

  async function run() {
    if (running.current) return
    running.current = true
    const code = latest.current.code ?? task.starter
    setBusy(true); setError('')
    update(id, old => ({ ...old, code: old.code ?? code, startedAt: old.startedAt ?? Date.now() }))
    try {
      const output = await executePython(task, code, 'test')
      if (!alive.current) return
      setResult(output)
      update(id, old => ({ ...old, checks: { code, passed: output.cases.filter(test => test.status === 'pass').length,
        total: task.cases.length, at: Date.now() } }))
    } catch (error) {
      if (alive.current) setError(error instanceof Error ? error.message : String(error))
    } finally {
      running.current = false
      if (alive.current) setBusy(false)
    }
  }
  return <section className="learning-challenge" aria-label={title}>
    <h3>{title}</h3><p>{task.objective}</p>
    <ul>{task.rules.map(rule => <li key={rule}><Rich text={rule} /></li>)}</ul>
    <details className="challenge-cases"><summary>Visible input and expected results</summary>
      {task.cases.map(test => <pre className="example" key={test.name}>{test.name}{'\n'}{JSON.stringify(test.args)}{' → '}{JSON.stringify(test.expected)}</pre>)}
    </details>
    <Editor key={id} label={`${title} code editor`} initialCode={record.code ?? task.starter}
      onChange={code => update(id, old => ({ ...old, code, startedAt: old.startedAt ?? Date.now() }))} />
    <p className="muted">Tab indents. Press Escape, then Tab, to leave the editor. Drafts save automatically.</p>
    <button className="button primary" onClick={() => void run()} disabled={busy}>{busy ? 'Checking…' : 'Check change'}</button>
    {record.checks && <p role="status" className={checksCurrent(record, task.cases.length) ? 'success' : ''}>
      {record.checks.code !== record.code ? 'Code changed. Check this version again.' : `${record.checks.passed} of ${record.checks.total} checks passed.`}
    </p>}
    {error && <p role="alert">{error}</p>}
    {result && <Tests task={task} result={result} busy={busy} jump={() => {}} />}
    {solution && <div className="challenge-solution">
      <button className="text-button" disabled={!record.checks} onClick={() => { setReveal(!reveal); update(id, old => ({ ...old, solutionSeen: true })) }}>
        {reveal ? 'Hide worked answer' : 'Compare with a worked answer'}
      </button>
      {!record.checks && <p className="muted">Make an attempt and run the checks before comparing the worked answer.</p>}
      {reveal && <pre className="example">{solution}</pre>}
    </div>}
  </section>
}

export function ReadingBridges({ quest, progress, update, renderExample }: { quest: string; progress: Progress; update: LearningUpdate; renderExample: (code: string) => ReactNode }) {
  const lesson = learningContentData.lessons[quest]
  if (!lesson) return null
  return <div id="reading-bridges">
    {lesson.sections.map(section => <section className="reading-section" key={section.title}>
      <h3>{section.title}</h3>{section.text.split('\n\n').map((text, i) => <p key={i}><Rich text={text} /></p>)}
      {section.trace && <div className="trace-scroll"><table className="learning-trace"><thead><tr>{section.trace.columns.map(column => <th scope="col" key={column}>{column}</th>)}</tr></thead>
        <tbody>{section.trace.rows.map((row, i) => <tr key={i}>{row.map((cell, j) => <td key={j}>{cell}</td>)}</tr>)}</tbody></table></div>}
      {section.example && renderExample(section.example.code)}
    </section>)}
    <p>Try these smaller changes before the quiz and chapter build. Compare a worked answer after making your own attempt.</p>
    {lesson.labs.map(lab => <Challenge key={lab.id} id={`lab:${quest}:${lab.id}`} title={lab.title} task={lab.task} solution={lab.solution}
      record={progress.learning?.[`lab:${quest}:${lab.id}`] ?? {}} update={update} />)}
  </div>
}

export function ReviewDesk({ progress, update, openSource }: { progress: Progress; update: LearningUpdate; openSource: (chapter: string) => void }) {
  const [selected, setSelected] = useState<string>()
  const [feedback, setFeedback] = useState(false)
  const [error, setError] = useState('')
  const reviews = learningContentData.reviews.map(review => ({ review, ...reviewAvailability(review, chapters, quests, progress) }))
  const active = reviews.find(item => item.review.id === selected && item.available)
  const id = active ? `review:${active.review.id}` : ''
  const record = progress.learning?.[id] ?? {}
  return <>
    <section className="hero hero-compact"><div className="hero-content"><h1>Review earlier skills</h1>
      <p>{reviews.filter(item => item.due).length} due · Short mixed challenges, separate from chapter credit.</p></div></section>
    <p>Reviews open after their source builds. The first reminder appears after three days or two later completed chapters. Successful unaided reviews return after 3, 7, 14, then 30 days. Misses or a worked answer bring the next reminder forward to tomorrow. Early practice is always available after unlocking.</p>
    <div className="review-grid">{reviews.map(({ review, available, due, dueAt }) => <article className="panel review-card" key={review.id}>
      <h2>{review.title}</h2>
      <p>{due ? 'Due now' : available ? `Next reminder ${new Date(dueAt!).toLocaleDateString()}` : 'Complete the source independent builds to open this review.'}</p>
      <p className="muted">{review.sources.map(source => chapters.find(chapter => chapter.id === source)?.title).join(' · ')}</p>
      <button className="button subtle" disabled={!available} onClick={() => { setSelected(review.id); setFeedback(false); setError('') }}>Open review</button>
    </article>)}</div>
    {active && <section className="panel review-session" key={id}>
      <h2>{active.review.title}</h2>
      <p>Start from memory. Use the sources if needed; record a worked answer honestly so the next reminder stays close.</p>
      <div className="portfolio-actions">{active.review.sources.map(source => <button className="text-button" key={source} onClick={() => openSource(source)}>Study {chapters.find(chapter => chapter.id === source)?.title}</button>)}</div>
      {active.review.questions.map((question, index) => <fieldset className="review-question" key={question.prompt}>
        <legend>{index + 1}. {question.prompt}</legend>
        {question.code && <pre className="example">{question.code}</pre>}
        {question.choices.map((choice, option) => <label key={choice}><input type="radio" name={`${id}-${index}`} checked={record.answers?.[index] === option}
          onChange={() => { setFeedback(false); update(id, old => ({ ...old, answers: active.review.questions.map((_, i) => i === index ? option : old.answers?.[i] ?? null) })) }} /> <Rich text={choice} /></label>)}
        {feedback && <p className={record.answers?.[index] === question.answer ? 'success' : 'error'}>{question.feedback}</p>}
      </fieldset>)}
      <Challenge id={id} title="Mixed coding challenge" task={active.review.task} solution={active.review.solution} record={record} update={update} />
      <label className="reflection-check"><input type="checkbox" checked={record.solutionSeen ?? false} onChange={event => update(id, old => ({ ...old, solutionSeen: event.target.checked }))} />I used a worked answer or outside help during this review.</label>
      <button className="button primary" disabled={feedback} onClick={() => {
        try { const next = finishReview(record, active.review); update(id, () => next); setFeedback(true); setError('') }
        catch (error) { setError((error as Error).message) }
      }}>Record review</button>
      {record.attempts?.length ? <button className="button subtle" onClick={() => {
        update(id, old => ({ ...old, answers: undefined, checks: undefined, solutionSeen: false })); setFeedback(false); setError('')
      }}>Start another attempt</button> : null}
      {error && <p role="alert">{error}</p>}
      {record.attempts?.length && <p role="status">Last review: {record.attempts.at(-1)!.score} of {record.attempts.at(-1)!.total}. Next reminder: {new Date(record.nextDueAt!).toLocaleDateString()}. {record.attempts.length} recorded attempts.</p>}
    </section>}
  </>
}

export function Demonstration({ chapter, progress, update }: { chapter: string; progress: Progress; update: LearningUpdate }) {
  const spec = learningContentData.demonstrations[chapter]
  const id = `demo:${chapter}`
  const record = progress.learning?.[id] ?? {}
  const [error, setError] = useState('')
  if (!spec) return null
  return <section className="demonstration">
    <h3>Demonstrate a requirement change</h3>
    <p>Complete the checked change challenge, then walk through how it connects to your full chapter artifact. The timer starts with your first edit or check and includes breaks. Help and the walkthrough are self-reported; this record is personal evidence.</p>
    <Challenge id={id} title={spec.title} task={spec.task} record={record} update={update} />
    {spec.walkthrough.map((prompt, index) => <div className="reflection" key={prompt}>
      <label htmlFor={`${id}-${index}`}>{prompt}</label>
      <textarea id={`${id}-${index}`} value={record.walkthrough?.[index] ?? ''} maxLength={4000}
        onChange={event => { const text = event.target.value; update(id, old => ({ ...old, walkthrough: spec.walkthrough.map((_, i) => i === index ? text : old.walkthrough?.[i] ?? '') })) }} />
    </div>)}
    <label>Help used during the challenge and walkthrough
      <select value={record.helpUsed === undefined ? '' : record.helpUsed ? 'yes' : 'no'} onChange={event => { const value = event.target.value; update(id, old => ({ ...old, helpUsed: value === '' ? undefined : value === 'yes' })) }}>
        <option value="">Choose an answer</option><option value="no">No outside help — self-reported</option><option value="yes">Used help — keep it as practice evidence</option>
      </select>
    </label>
    <button className="button primary" onClick={() => {
      try { const next = finishDemonstration(record, spec.task.cases.length); update(id, () => next); setError('') }
      catch (error) { setError((error as Error).message) }
    }}>Record demonstration snapshot</button>
    {error && <p role="alert">{error}</p>}
    {record.evidence && <details className="evidence-snapshot"><summary>Recorded {new Date(record.evidence.at).toLocaleString()} · {Math.max(1, Math.round((record.evidence.at-record.evidence.startedAt)/60000))} elapsed minutes · {record.evidence.helpUsed ? 'with help' : 'no help, self-reported'}</summary>
      <p>{record.evidence.passed} of {record.evidence.total} change checks passed. This snapshot retains the checked code and walkthrough even if you edit the draft.</p>
      <pre className="example">{record.evidence.code}</pre>{record.evidence.walkthrough.map((text, i) => <p key={i}>{text}</p>)}
    </details>}
  </section>
}
