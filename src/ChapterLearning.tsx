import { useEffect, useRef, useState } from 'react'
import { BookOpen, Check, CircleX, ClipboardList, FileText, Play, ScrollText, Shield } from 'lucide-react'
import type { Assessment, Chapter, CodingQuest, Cycle } from './content'
import type { ActiveTest, AssessmentDraft, AssessmentRecord } from './progress'
import { Choice, Rich } from './Learning'
import { executePython } from './runner'

export function ReadingPage({ cycle, quest, initialPosition, onPosition, finished, onQuiz, onNotes }: {
  cycle: Cycle; quest: CodingQuest; initialPosition: number; finished: boolean
  onPosition: (position: number) => void; onQuiz: () => void; onNotes: () => void
}) {
  const [output, setOutput] = useState('')
  const [running, setRunning] = useState(false)
  const initial = useRef(initialPosition)
  const savePosition = useRef(onPosition)
  savePosition.current = onPosition

  useEffect(() => {
    window.scrollTo(0, initial.current)
    const save = () => savePosition.current(window.scrollY)
    window.addEventListener('scroll', save, { passive: true })
    return () => window.removeEventListener('scroll', save)
  }, [])

  async function runExample() {
    setRunning(true)
    setOutput('')
    try {
      const result = await executePython(quest.task, cycle.reading.run, 'run')
      setOutput(result.diagnostic?.message ?? (result.stdout.trimEnd() || 'The example finished without printing output.'))
    } catch (error) {
      setOutput(error instanceof Error ? error.message : String(error))
    } finally {
      setRunning(false)
    }
  }

  return <div className="reading-layout">
    <article className="panel study-panel">
      <div className="panel-heading"><BookOpen size={17} /><h2>Concept reading</h2></div>
      <div className="study-body">
        {cycle.reading.sections.map((section, index) => <section key={section.title} id={`reading-section-${index + 1}`} className="reading-section">
          <h3>{section.title}</h3>
          <p><Rich text={section.text} /></p>
        </section>)}
        <section id="reading-example" className="reading-section run-example">
          <h3>Worked example</h3>
          <pre className="example">{cycle.reading.run}</pre>
          <Choice question={quest.prediction} />
          <button className="button subtle" type="button" onClick={() => void runExample()} disabled={running}><Play size={14} />{running ? 'Running example…' : 'Run example'}</button>
          {output && <pre className="example" role="status">{output}</pre>}
        </section>
        <div className="study-actions">
          <button className="button primary" onClick={onQuiz}>{finished ? 'Open reading quiz' : 'Continue to reading quiz'}</button>
        </div>
      </div>
    </article>
    <aside className="panel reading-index" aria-label="In this reading">
      <div className="panel-heading"><ScrollText size={16} /><h2>In this reading</h2></div>
      <div className="study-aside">
        <p>{cycle.reading.topic}</p>
        <ul>{cycle.reading.sections.map((section, index) => <li key={section.title}><a href={`#reading-section-${index + 1}`}>{section.title}</a></li>)}
          <li><a href="#reading-example">Worked example</a></li></ul>
        <button className="button subtle" onClick={onNotes}><FileText size={15} /> Chapter notes</button>
      </div>
    </aside>
  </div>
}

interface AssessmentProps {
  assessment: Assessment
  record?: AssessmentRecord
  active?: ActiveTest
  closed: boolean
  onStart?: () => void
  onDraft?: (draft: AssessmentDraft) => void
  onSubmit: (draft: AssessmentDraft) => void
  onExit?: () => void
  onRead?: (reference: string) => void
  onContinue?: () => void
}

export function AssessmentPage({ assessment, record, active, closed, onStart, onDraft, onSubmit, onExit, onRead, onContinue }: AssessmentProps) {
  const count = assessment.variants[0].length
  const availableVariant = (record?.nextVariant ?? 0) % assessment.variants.length
  const initialVariant = active?.variant ?? record?.draft?.variant ?? availableVariant
  const [answers, setAnswers] = useState<Array<number | null>>(record?.draft?.answers ?? Array(count).fill(null))
  const [reviewIndex, setReviewIndex] = useState<number | undefined>(undefined)
  const [retrying, setRetrying] = useState(false)
  const heading = useRef<HTMLHeadingElement>(null)
  const attempts = record?.attempts ?? []
  const review = !active && !retrying && !record?.draft ? attempts[reviewIndex ?? attempts.length - 1] : undefined
  const showForm = closed ? Boolean(active) : !review
  const variant = assessment.variants[initialVariant]
  const answered = answers.filter(answer => answer !== null).length
  const submittedVariant = review && assessment.variants[review.variant]
  const title = active ? 'Questions' : closed ? 'Chapter test' : 'Reading quiz'

  useEffect(() => { if (active) heading.current?.focus({ preventScroll: true }) }, [active])

  function startQuiz() {
    const draft = { variant: availableVariant, answers: Array<number | null>(count).fill(null) }
    setAnswers(draft.answers)
    setRetrying(true)
    onDraft?.(draft)
    window.scrollTo(0, 0)
    window.requestAnimationFrame(() => heading.current?.focus({ preventScroll: true }))
  }

  return <section className="panel study-panel assessment-panel">
    <div className="panel-heading">{closed ? <Shield size={17} /> : <ClipboardList size={17} />}<h2 ref={heading} tabIndex={-1}>{title}</h2></div>
    <div className="study-body">
      <div className="assessment-standard">
        <p><strong>Pass with {assessment.minimum} of {count} correct.</strong> {closed ? active ? 'Closed-book attempt in progress.' : 'The test is closed-book within the app.' : 'You can use the reading and your notes.'}</p>
        {active && <button className="button subtle" onClick={onExit}>Exit test and study</button>}
        {!closed && onRead && <button className="button subtle" onClick={() => onRead(variant[0].reference)}><BookOpen size={15} /> Open reading</button>}
      </div>
      {review && <section className="assessment-review" aria-label="Attempt feedback">
        <h3 className={review.result === 'passed' ? 'success' : review.result === 'failed' ? 'error' : ''} role="status">
          {review.result === 'abandoned' ? 'Attempt ended' : `${review.result === 'passed' ? 'Passed' : 'Try again'} · ${review.score} of ${count} correct`}
        </h3>
        {review.result === 'abandoned' && <p>Start a fresh attempt whenever you’re ready.</p>}
        {review.result !== 'abandoned' && submittedVariant && <ol className="attempt-feedback">
          {submittedVariant.map((question, index) => {
            const correct = question.answer === review.answers[index]
            return <li key={question.prompt} className={correct ? 'result-correct' : 'result-missed'}>
              <div className="result-topic">{correct ? <Check size={16} /> : <CircleX size={16} />}<strong>{correct ? 'Correct' : 'Review'} · {question.topic}</strong></div>
              <p><Rich text={question.prompt} /></p>
              {question.code && <pre className="example">{question.code}</pre>}
              <p><span className="muted">Your answer</span> <Rich text={question.choices[review.answers[index] ?? -1] ?? 'No answer'} /></p>
              {!correct && <><p><Rich text={question.feedback} /></p>{onRead && <button className="text-button" onClick={() => onRead(question.reference)}>Review this reading</button>}</>}
            </li>
          })}
        </ol>}
        {attempts.length > 1 && <label className="review-select">Attempt history
          <select value={reviewIndex ?? attempts.length - 1} onChange={event => setReviewIndex(Number(event.target.value))}>
            {attempts.map((attempt, index) => <option key={index} value={index}>{new Date(attempt.at).toLocaleString()} · {attempt.result}</option>)}
          </select>
        </label>}
      </section>}
      {!showForm && <div className="study-actions">
        {record?.passed && onContinue && <button className="button primary" onClick={onContinue}>{closed ? 'Open chapter coding mission' : 'Open coding practice'}</button>}
        {(!record?.passed || !closed) && <button className={`button ${record?.passed ? 'subtle' : 'primary'}`} onClick={closed ? onStart : startQuiz}>
          {closed ? review ? 'Start fresh attempt' : 'Start chapter test' : record?.passed ? 'Try a new quiz variant' : 'Retry quiz'}
        </button>}
      </div>}
      {closed && !active && !review && <p>Exit to study at any point. Leaving ends that attempt, and you can start a new variant immediately.</p>}
      {showForm && <form className="choice assessment-form" onSubmit={event => {
        event.preventDefault()
        if (answered !== count) return
        setRetrying(false)
        setReviewIndex(undefined)
        onSubmit({ variant: initialVariant, answers })
        window.requestAnimationFrame(() => heading.current?.focus({ preventScroll: true }))
      }}>
        {variant.map((question, index) => <section className="assessment-item" key={question.prompt}>
          {question.code && <pre className="example" id={`trace-${index}`}>{question.code}</pre>}
          <fieldset aria-describedby={question.code ? `trace-${index}` : undefined}>
            <legend><span className="question-position">{index + 1}.</span> <Rich text={question.prompt} /></legend>
            {question.choices.map((option, optionIndex) => <label key={option} className={answers[index] === optionIndex ? 'selected' : ''}>
              <input type="radio" name={`question-${index}`} checked={answers[index] === optionIndex} onChange={() => {
                const next = answers.map((answer, item) => item === index ? optionIndex : answer)
                setAnswers(next)
                if (!closed) onDraft?.({ variant: initialVariant, answers: next })
              }} />
              <span><Rich text={option} /></span>
            </label>)}
          </fieldset>
        </section>)}
        <div className="study-actions">
          <button className="button primary" disabled={answered !== count}>Submit {closed ? 'chapter test' : 'quiz'}</button>
          <span className="muted">{answered} of {count} answered</span>
        </div>
      </form>}
    </div>
  </section>
}

export function ChapterReferences({ chapter, notes, onNotes, onRead, canRead }: {
  chapter: Chapter; notes: string; onNotes: (value: string) => void
  onRead: (quest: string) => void; canRead: (quest: string) => boolean
}) {
  const [draft, setDraft] = useState(notes)
  return <div className="dialog-body references-body">
    <ul className="reference-list">{chapter.cycles.map(cycle => <li key={cycle.quest}>
      <button className="text-button" onClick={() => onRead(cycle.quest)} disabled={!canRead(cycle.quest)}><BookOpen size={15} /> {cycle.reading.title}</button>
    </li>)}</ul>
    <div className="reflection">
      <label htmlFor="chapter-notes">Your notes for {chapter.title}</label>
      <textarea id="chapter-notes" value={draft} maxLength={10000} onChange={event => {
        setDraft(event.target.value)
        onNotes(event.target.value)
      }} />
    </div>
  </div>
}
