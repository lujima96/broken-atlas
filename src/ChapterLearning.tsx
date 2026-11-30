import { useEffect, useRef, useState } from 'react'
import { BookOpen, Check, CircleX, ClipboardList, FileText, Play, ScrollText, Shield } from 'lucide-react'
import { learningContentData, type Assessment, type Chapter, type ConceptQuest, type Cycle, type Task } from './content'
import type { ActiveTest, AssessmentDraft, AssessmentRecord } from './progress'
import { Choice, Rich } from './Learning'
import { executePython } from './runner'
import { ReadingBridges, type LearningUpdate } from './LearningWorkbench'
import type { Progress } from './progress'

function ReadingExample({ task, code, input, label = 'Run example', children }: {
  task: Task; code: string; input?: string[]; label?: string; children?: React.ReactNode
}) {
  const [output, setOutput] = useState('')
  const [running, setRunning] = useState(false)

  async function runExample() {
    setRunning(true)
    setOutput('')
    try {
      const result = await executePython(task, code, 'run', { input })
      setOutput(result.diagnostic?.message ?? (result.stdout.trimEnd() || 'The example finished without printing output.'))
    } catch (error) {
      setOutput(error instanceof Error ? error.message : String(error))
    } finally {
      setRunning(false)
    }
  }

  return <div className="worked-example">
    <pre className="example">{code}</pre>
    {input?.length ? <p className="example-input">Sample input <code>{input.join(', ')}</code></p> : null}
    {children}
    <button className="button subtle" type="button" onClick={() => void runExample()} disabled={running}><Play size={14} />{running ? 'Running example…' : label}</button>
    {output && <pre className="example" role="status">{output}</pre>}
  </div>
}

export function ReadingPage({ cycle, quest, initialPosition, targetSection, onPosition, finished, onQuiz, onNotes, progress, updateLearning }: {
  cycle: Cycle; quest: ConceptQuest; initialPosition: number; targetSection?: string; finished: boolean
  onPosition: (position: number) => void; onQuiz: () => void; onNotes: () => void
  progress: Progress; updateLearning: LearningUpdate
}) {
  const initial = useRef(initialPosition)
  const savePosition = useRef(onPosition)
  savePosition.current = onPosition

  useEffect(() => {
    const sectionIndex = cycle.reading.sections.findIndex(section => section.title === targetSection)
    const sectionHeading = sectionIndex >= 0 ? document.getElementById(`reading-heading-${sectionIndex + 1}`) : null
    if (sectionHeading) {
      sectionHeading.closest('section')?.scrollIntoView({ block: 'start' })
      sectionHeading.focus({ preventScroll: true })
      savePosition.current(window.scrollY)
    } else window.scrollTo(0, initial.current)
    const save = () => savePosition.current(window.scrollY)
    window.addEventListener('scroll', save, { passive: true })
    return () => window.removeEventListener('scroll', save)
  }, [])

  return <div className="reading-layout">
    <article className="panel study-panel">
      <div className="panel-heading"><BookOpen size={17} /><h2>Concept reading</h2></div>
      <div className="study-body">
        {cycle.reading.sections.map((section, index) => <section key={section.title} id={`reading-section-${index + 1}`} className="reading-section">
          <h3 id={`reading-heading-${index + 1}`} tabIndex={-1}>{section.title}</h3>
          {section.text.split('\n\n').map((paragraph, index) => <p key={index}><Rich text={paragraph} /></p>)}
          {section.example && <ReadingExample task={quest.task} code={section.example.code} input={section.example.input} label={`Run example: ${section.title}`} />}
        </section>)}
        <ReadingBridges quest={quest.id} progress={progress} update={updateLearning}
          renderExample={code => <ReadingExample task={quest.task} code={code} />} />
        <section id="reading-example" className="reading-section run-example">
          <h3>Worked example</h3>
          <ReadingExample task={quest.task} code={cycle.reading.run}><Choice question={quest.prediction} /></ReadingExample>
        </section>
        <section id="reading-checkpoint" className="reading-section">
          <h3>Check your reasoning</h3>
          <p><Rich text={cycle.reading.checkpoint.prompt} /></p>
          <details className="reasoning-check">
            <summary>Compare your answer</summary>
            <p><Rich text={cycle.reading.checkpoint.reasoning} /></p>
          </details>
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
          {learningContentData.lessons[quest.id] && <li><a href="#reading-bridges">Bridge lessons and mini-labs</a></li>}
          <li><a href="#reading-example">Worked example</a></li>
          <li><a href="#reading-checkpoint">Check your reasoning</a></li></ul>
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
  onSubmit?: (draft: AssessmentDraft) => void
  onExit?: () => void
  onRead?: (reference: string, topic?: string) => void
  onContinue?: () => void
  nextLabel?: string
  earlier?: { assessment: Assessment; record: AssessmentRecord }
  archives?: Array<{ assessment: Assessment; record: AssessmentRecord }>
  reviewOnly?: boolean
}

export function AssessmentPage({ assessment, record, active, closed, onStart, onDraft, onSubmit, onExit, onRead, onContinue, nextLabel, earlier, archives = [], reviewOnly = false }: AssessmentProps) {
  const count = assessment.variants[0].length
  const availableVariant = (record?.nextVariant ?? 0) % assessment.variants.length
  const initialVariant = active?.variant ?? record?.draft?.variant ?? availableVariant
  const [answers, setAnswers] = useState<Array<number | null>>(record?.draft?.answers ?? Array(count).fill(null))
  const [reviewIndex, setReviewIndex] = useState<number | undefined>(undefined)
  const [retrying, setRetrying] = useState(false)
  const heading = useRef<HTMLHeadingElement>(null)
  const attempts = record?.attempts ?? []
  const review = !active && !retrying && (!record?.draft || reviewOnly) ? attempts[reviewIndex ?? attempts.length - 1] : undefined
  const passedEarlier = Boolean(earlier?.record.passed || archives.some(item => item.record.passed))
  const passed = Boolean(record?.passed) || passedEarlier
  const showForm = !reviewOnly && (closed ? Boolean(active) : !review && (!passedEarlier || retrying || Boolean(record?.draft)))
  const variant = assessment.variants[initialVariant]
  const answered = answers.filter(answer => answer !== null).length
  const submittedVariant = review && assessment.variants[review.variant]
  const title = reviewOnly ? (closed ? 'Earlier chapter test' : 'Earlier quiz') : active ? 'Questions' : closed ? 'Chapter test' : 'Reading quiz'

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
      {passedEarlier && !review && !showForm && <p className="earlier-pass success" role="status">{closed
        ? 'Your earlier chapter test pass still counts. The expanded test is available for practice.'
        : 'Your earlier quiz pass still counts. The diagnostic quiz is available for practice.'}</p>}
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
              {!correct && <><p><Rich text={question.feedback} /></p>{onRead && <button className="text-button" onClick={() => onRead(question.reference, question.topic)}>Review this reading</button>}</>}
            </li>
          })}
        </ol>}
        {attempts.length > 1 && <label className="review-select">Attempt history
          <select value={reviewIndex ?? attempts.length - 1} onChange={event => setReviewIndex(Number(event.target.value))}>
            {attempts.map((attempt, index) => <option key={index} value={index}>{new Date(attempt.at).toLocaleString()} · {attempt.result}</option>)}
          </select>
        </label>}
      </section>}
      {!showForm && !reviewOnly && <div className="study-actions">
        {passed && onContinue && <button className="button primary" onClick={onContinue}>{closed ? 'Open chapter coding mission' : nextLabel ? `Open ${nextLabel}` : 'Open coding practice'}</button>}
        {(!passed || !closed || (passedEarlier && !record?.passed)) && <button className={`button ${passed ? 'subtle' : 'primary'}`} onClick={closed ? onStart : startQuiz}>
          {closed ? review ? 'Start fresh attempt' : passedEarlier ? 'Try the expanded test' : 'Start chapter test' : passedEarlier && !review ? 'Try the diagnostic quiz' : passed ? 'Try a new quiz variant' : 'Retry quiz'}
        </button>}
      </div>}
      {closed && !active && !review && <p>Exit to study at any point. Leaving ends that attempt, and you can start a new variant immediately.</p>}
      {showForm && <form className="choice assessment-form" onSubmit={event => {
        event.preventDefault()
        if (answered !== count) return
        setRetrying(false)
        setReviewIndex(undefined)
        onSubmit?.({ variant: initialVariant, answers })
        window.requestAnimationFrame(() => heading.current?.focus({ preventScroll: true }))
      }}>
        {variant.map((question, index) => <section className="assessment-item" key={question.prompt}>
          {question.code && <pre className="example" id={`trace-${index}`}>{question.code}</pre>}
          <fieldset aria-describedby={question.code ? `trace-${index}` : undefined}>
            <legend><span className="question-position">{index + 1}.</span> <Rich text={question.prompt} /></legend>
            {(question.choiceOrder ?? question.choices.map((_, optionIndex) => optionIndex)).map(optionIndex =>
              <label key={optionIndex} className={answers[index] === optionIndex ? 'selected' : ''}>
                <input type="radio" name={`question-${index}`} checked={answers[index] === optionIndex} onChange={() => {
                  const next = answers.map((answer, item) => item === index ? optionIndex : answer)
                  setAnswers(next)
                  if (!closed) onDraft?.({ variant: initialVariant, answers: next })
                }} />
                <span><Rich text={question.choices[optionIndex]} /></span>
              </label>)}
          </fieldset>
        </section>)}
        <div className="study-actions">
          <button className="button primary" disabled={answered !== count}>Submit {closed ? 'chapter test' : 'quiz'}</button>
          <span className="muted">{answered} of {count} answered</span>
        </div>
      </form>}
      {earlier && <details className="earlier-feedback"><summary>{closed ? 'Earlier chapter test feedback' : 'Earlier quiz feedback'}</summary>
        <AssessmentPage assessment={earlier.assessment} record={earlier.record} closed={closed} reviewOnly onRead={onRead} />
      </details>}
      {archives.map(item => <details className="earlier-feedback" key={item.assessment.version ?? 1}>
        <summary>Earlier quiz feedback · version {item.assessment.version ?? 1}</summary>
        <AssessmentPage assessment={item.assessment} record={item.record} closed={false} reviewOnly onRead={onRead} />
      </details>)}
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
