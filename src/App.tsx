import { lazy, Suspense, useCallback, useEffect, useRef, useState, type CSSProperties } from 'react'
import { BookOpen, Check, ChevronRight, ClipboardList, Code2, Compass, FileText, Flame, Gem, LockKeyhole, Map, MapPin, Menu, Mountain, Settings2, Shield, Sparkles } from 'lucide-react'
import { beginnerQuest, chapters, founderQuest, quests, type ConceptQuest } from './content'
import { abandonTest, assessmentKey, buildCampaign, chapterKey, independentBuildKey, quizKey, recordAssessment, recordKey, resolveStep, scoreAssessment, stateLabels, stepId, stepLabels, type ChapterPath, type Step, type StepKind } from './campaign'
import { AssessmentPage, ChapterReferences, ReadingPage } from './ChapterLearning'
import { Delve, WorldEffect } from './Learning'
import { loadProgress, saveProgress, saveRecovery, type AssessmentDraft, type Progress, type QuestRecord, type Track } from './progress'
import { Dialog } from './Dialog'

const QuestWorkspace = lazy(() => import('./QuestWorkspace').then(module => ({ default: module.QuestWorkspace })))
const blankRecord: QuestRecord = {}
const optional = (step: Step) => step.optional || step.kind === 'review'

type View = 'chapter' | 'map' | 'ledger'
type SaveState = 'saved' | 'saving' | 'unavailable'

function CompassMark() {
  return <span className="compass-mark" aria-hidden="true"><Compass size={23} strokeWidth={1.35} /></span>
}

function StepIcon({ step }: { step: Step }) {
  const Icon = step.state === 'passed' ? Check : step.state === 'locked' ? LockKeyhole :
    step.kind === 'reading' ? BookOpen : step.kind === 'quiz' ? ClipboardList : step.kind === 'test' ? Shield : step.kind === 'review' ? Gem : Code2
  return <Icon size={15} aria-hidden="true" />
}

function PathSteps({ path, active, open, rail = false }: {
  path: ChapterPath; active: string; open: (id: string) => void; rail?: boolean
}) {
  return <ol className={rail ? 'rail-steps' : 'chapter-steps'} aria-label={`${path.chapter.title} steps`}>
    {path.steps.map(step => <li key={step.id}>
      <button className={`path-step ${step.state}`} disabled={step.state === 'locked'} onClick={() => open(step.id)}
        aria-current={active === step.id ? 'step' : undefined} title={step.reason}>
        <span className="path-marker"><StepIcon step={step} /></span>
        <span className="path-step-text"><strong>{step.title}</strong>
          <span>{step.optional ? 'Optional · ' : step.title === stepLabels[step.kind] ? '' : `${stepLabels[step.kind]} · `}{stateLabels[step.state]}</span>
          {step.reason && !rail && <span className="lock-reason">{step.reason}</span>}
        </span>
      </button>
    </li>)}
  </ol>
}

export function App() {
  const [progress, setProgress] = useState<Progress | null>(null)
  const current = useRef<Progress | null>(null)
  const timer = useRef<number | undefined>(undefined)
  const [saved, setSaved] = useState<SaveState>('saved')
  const [view, setView] = useState<View>('chapter')
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [referencesOpen, setReferencesOpen] = useState(false)
  const [readingTarget, setReadingTarget] = useState<string>()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  useEffect(() => {
    let mounted = true
    void loadProgress().then(value => {
      if (!mounted) return
      const start = new URLSearchParams(window.location.search).get('start')
      if (start === 'beginner' && !Object.keys(value.records).length && !Object.keys(value.readings).length && !Object.keys(value.assessments).length) {
        value = { ...value, active: stepId('reading', beginnerQuest), track: 'beginner' }
      }
      current.current = value
      setProgress(value)
    })
    const flush = () => {
      if (!current.current) return
      saveRecovery(current.current)
      void saveProgress(current.current).catch(() => {})
    }
    const onPageHide = (event: PageTransitionEvent) => {
      if (current.current?.activeTest) {
        const ended = abandonTest(current.current)
        current.current = ended
        window.clearTimeout(timer.current)
        if (event.persisted) setProgress(ended)
      }
      flush()
    }
    const onVisibility = () => { if (document.visibilityState === 'hidden') flush() }
    window.addEventListener('pagehide', onPageHide)
    document.addEventListener('visibilitychange', onVisibility)
    return () => {
      mounted = false
      window.clearTimeout(timer.current)
      window.removeEventListener('pagehide', onPageHide)
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [])

  const update = useCallback((change: (value: Progress) => Progress, redraw = true) => {
    if (!current.current) return
    const next = change(current.current)
    if (next === current.current) return
    current.current = next
    if (redraw) setProgress(next)
    setSaved('saving')
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => {
      const recovery = saveRecovery(next)
      void saveProgress(next).then(
        () => { if (current.current === next) setSaved('saved') },
        () => { if (current.current === next) setSaved(recovery ? 'saved' : 'unavailable') },
      )
    }, 150)
  }, [])

  function updateRecord(key: string, change: (record: QuestRecord) => QuestRecord, redraw = true) {
    update(value => ({ ...value, records: { ...value.records, [key]: change(value.records[key] ?? blankRecord) } }), redraw)
  }

  if (!progress) return <div className="loading-shell" role="status"><CompassMark /> Opening the Atlas…</div>

  const paths = buildCampaign(chapters, quests, progress, founderQuest)
  const active = resolveStep(paths, progress.active, progress.track === 'founder')
  const path = paths.find(item => item.steps.includes(active))!
  const { chapter } = path
  const remainingSteps = path.steps.slice(path.steps.indexOf(active) + 1)
  const next = remainingSteps.find(item => !optional(item)) ?? paths[paths.indexOf(path) + 1]?.steps[0]
  const { settings } = progress
  const quest = active.quest
  const independentBuild = active.kind === 'mission-variant'
  const recordId = quest ? (independentBuild ? independentBuildKey(quest) : recordKey(quest)) : ''
  const record = progress.records[recordId] ?? blankRecord
  const earlierDraft = independentBuild && quest ? progress.records[recordKey(quest)] : undefined
  const key = assessmentKey(chapter, active)
  const noteKey = chapterKey(chapter)
  const reading = progress.readings[key]
  const assessment = active.kind === 'test' ? chapter.test : active.cycle?.quiz
  const resultKey = active.kind === 'quiz' && assessment ? quizKey(chapter, active, assessment) : key
  const assessmentRecord = progress.assessments[resultKey]
  const earlierQuiz = active.kind === 'quiz' ? active.cycle?.earlierQuiz : undefined
  const earlierRecord = earlierQuiz && progress.assessments[quizKey(chapter, active, earlierQuiz)]
  const activeTest = progress.activeTest?.key === key ? progress.activeTest : undefined
  const restored = paths.filter(item => item.restored)
  const independent = quests.filter(item => progress.records[recordKey(item)]?.independentAt || progress.records[independentBuildKey(item)]?.independentAt)
  const theme = { 'data-contrast': settings.contrast, 'data-reduced-motion': settings.reducedMotion, style: { '--editor-size': `${settings.fontSize}px` } as CSSProperties }

  function showChapter(kind?: StepKind, focusReadingSection = false) {
    setView('chapter')
    setSidebarOpen(false)
    setReferencesOpen(false)
    if (kind !== 'reading') window.scrollTo(0, 0)
    if (!focusReadingSection) window.requestAnimationFrame(() => document.getElementById('quest-title')?.focus({ preventScroll: true }))
  }

  function select(id: string, topic?: string) {
    const step = paths.flatMap(path => path.steps).find(item => item.id === id)
    if (!step || step.state === 'locked' || current.current?.activeTest) return
    setReadingTarget(topic)
    update(value => ({ ...value, active: id }))
    showChapter(step.kind, Boolean(topic))
  }

  function openView(target: View) {
    if (current.current?.activeTest) return
    setView(target)
    setSidebarOpen(false)
    window.scrollTo(0, 0)
  }

  function openTrack(track: Track) {
    if (current.current?.activeTest) return
    const id = stepId('reading', track === 'founder' ? founderQuest : beginnerQuest)
    setReadingTarget(undefined)
    update(value => ({ ...value, active: id, track }))
    showChapter('reading')
  }

  function openReading(id: string, topic?: string) {
    const reading = path.steps.find(step => step.id === stepId('reading', id))
    const target = reading?.cycle?.reading.sections.some(section => section.title === topic) ? topic : undefined
    select(stepId('reading', id), target)
  }

  function finishReading() {
    if (active.kind !== 'reading' || !quest || current.current?.activeTest) return
    update(value => ({
      ...value, active: stepId('quiz', quest.id),
      readings: { ...value.readings, [key]: { position: value.readings[key]?.position ?? 0, finished: true } },
    }))
    showChapter()
  }

  function saveDraft(draft: AssessmentDraft) {
    if (active.kind !== 'quiz') return
    update(value => value.activeTest ? value : ({
      ...value, assessments: { ...value.assessments, [resultKey]: { ...(value.assessments[resultKey] ?? { attempts: [] }), draft } },
    }), false)
  }

  function startTest() {
    if (active.kind !== 'test' || active.state === 'passed') return
    update(value => {
      if (value.activeTest) return value
      const variant = (value.assessments[key]?.nextVariant ?? 0) % chapter.test.variants.length
      const next = { ...value, active: active.id, activeTest: { key, variant } }
      saveRecovery(next)
      return next
    })
    setSettingsOpen(false)
    setReferencesOpen(false)
    window.scrollTo(0, 0)
  }

  function endTest() {
    const firstReading = path.steps[0]
    setReadingTarget(undefined)
    update(value => ({ ...abandonTest(value), active: firstReading.id }))
    showChapter('reading')
  }

  function submitAssessment(draft: AssessmentDraft) {
    if (!assessment || (active.kind !== 'quiz' && active.kind !== 'test')) return
    const score = scoreAssessment(assessment, draft.variant, draft.answers)
    if (score === null) return
    update(value => {
      if (active.kind === 'test' && (value.activeTest?.key !== key || value.activeTest.variant !== draft.variant)) return value
      if (active.kind === 'quiz' && value.activeTest) return value
      return recordAssessment({ ...value, activeTest: undefined }, resultKey, {
        ...draft, at: Date.now(), score, result: score >= assessment.minimum ? 'passed' : 'failed',
      })
    })
    window.scrollTo(0, 0)
  }

  if (activeTest) return <div className="app test-shell" {...theme}>
    <header className="test-topbar"><div className="brand"><CompassMark /><span>The Broken Atlas</span></div><span><Shield size={16} /> Closed-book test</span></header>
    <main className="test-main" id="main">
      <p className="micro">{chapter.title}</p>
      <h1>Chapter test</h1>
      <AssessmentPage key={`${key}-active-${activeTest.variant}`} assessment={chapter.test} record={assessmentRecord} active={activeTest}
        closed onSubmit={submitAssessment} onExit={endTest} />
    </main>
  </div>

  const phase = active.kind === 'transfer' || active.kind === 'mission-variant' ? 'transfer' : 'practice'
  const mission = active.kind === 'mission' || active.kind === 'mission-variant'
  const stepTitle = active.kind === 'reading' && quest && path.checkpoint ? quest.title : active.title
  const stepSummary = active.kind === 'reading' ? active.cycle!.reading.topic : quest?.competency ?? chapter.summary

  return <div className="app" {...theme}>
    <a className="skip-link" href="#main">Skip to chapter content</a>
    <header className="topbar">
      <div className="top-brand">
        <button className="icon-button mobile-menu" aria-expanded={sidebarOpen} aria-label="Toggle campaign navigation" onClick={() => setSidebarOpen(!sidebarOpen)}><Menu size={21} /></button>
        <button className="brand" onClick={() => openView('chapter')} aria-label="The Broken Atlas, chapter path"><CompassMark /><span>The Broken Atlas</span></button>
      </div>
      <nav className="top-nav" aria-label="Main">
        <button className={view === 'chapter' ? 'current' : ''} aria-current={view === 'chapter' ? 'page' : undefined} onClick={() => openView('chapter')}><BookOpen size={16} /><span>Chapter path</span></button>
        <button className={view === 'map' ? 'current' : ''} aria-current={view === 'map' ? 'page' : undefined} onClick={() => openView('map')}><Map size={16} /><span>World map</span></button>
        <button className={view === 'ledger' ? 'current' : ''} aria-current={view === 'ledger' ? 'page' : undefined} onClick={() => openView('ledger')}><Sparkles size={16} /><span>Guild ledger</span></button>
      </nav>
      <div className="top-actions">
        <div className={'save-status ' + saved} aria-live="polite"><span />{saved === 'saved' ? 'Saved locally' : saved === 'saving' ? 'Saving…' : 'Save unavailable'}</div>
        <button className="icon-button settings-button" aria-label="Settings" title="Settings" onClick={() => setSettingsOpen(true)}><Settings2 size={19} /></button>
      </div>
    </header>

    <aside className={'campaign ' + (sidebarOpen ? 'sidebar-open' : '')} aria-label="Campaign">
      <div className="rail-top">
        <div className="micro rail-kicker">{chapter.stage ?? 'Python Foundations'}</div>
        <button className="region-nav" onClick={() => openView('map')}><span className="region-icon"><Mountain size={20} /></span><span><strong>{chapter.title}</strong><small>{path.restored ? 'Chapter restored' : 'Chapter route'}</small></span><ChevronRight size={13} className="region-chevron" /></button>
      </div>
      <nav className="lesson-nav" aria-label="Chapter steps">
        <PathSteps path={path} active={view === 'chapter' ? active.id : ''} open={select} rail />
      </nav>
      <div className="rail-bottom">
        <div className="region-progress">
          <div><span>Regions restored</span><strong>{restored.length} / {paths.length}</strong></div>
          <div className="region-progress-track" aria-hidden="true"><span style={{ width: `${restored.length / paths.length * 100}%` }} /></div>
        </div>
        <button className="beginner-link" onClick={() => openTrack(progress.track === 'founder' ? 'beginner' : 'founder')}>
          {progress.track === 'founder' ? <BookOpen size={14} /> : <Compass size={14} />}
          {progress.track === 'founder' ? 'Start at Python zero' : 'Resume Skyport Courier'}
        </button>
      </div>
    </aside>
    {sidebarOpen && <button className="sidebar-scrim" aria-label="Close campaign navigation" onClick={() => setSidebarOpen(false)} />}

    <main className="main" id="main">
      {view === 'chapter' && <>
        <div className="breadcrumbs"><button onClick={() => openView('map')}><MapPin size={14} /> {chapter.title}</button><ChevronRight size={13} /><span>{stepLabels[active.kind]}</span><ChevronRight size={13} /><span className={active.state === 'passed' ? 'success' : ''}>{stateLabels[active.state]}</span></div>
        <section className={'hero ' + (path.restored ? 'hero-restored' : '')} aria-labelledby="quest-title">
          <div className="hero-content">
            <div className="hero-kicker micro"><span className="gold-diamond" /> {quest?.number === '04.b' && !mission ? (path.checkpoint ? 'Founder checkpoint · Lesson 04.b' : 'Lesson 04.b') : stepLabels[active.kind]}</div>
            <h1 id="quest-title" tabIndex={-1}>{stepTitle}</h1>
            <p>{stepSummary}</p>
          </div>
          {quest && <div className="hero-label"><MapPin size={13} />{quest.location}{path.restored ? ' · Restored' : ''}</div>}
        </section>
        {path.checkpoint && active.id === stepId('reading', founderQuest) && !reading?.finished &&
          <div className="panel entry-guide">
            <p>New to programming? Begin with your first Python script at Ember Road.</p>
            <button className="button subtle" onClick={() => openTrack('beginner')}><BookOpen size={15} /> Start at Python zero</button>
          </div>}
        {active.kind === 'reading' && quest && active.cycle && <ReadingPage key={active.id} cycle={active.cycle} quest={quest as ConceptQuest}
          initialPosition={reading?.position ?? 0} targetSection={readingTarget} finished={Boolean(reading?.finished)} onQuiz={finishReading} onNotes={() => setReferencesOpen(true)}
          onPosition={position => update(value => ({ ...value, readings: { ...value.readings, [key]: { ...value.readings[key], position } } }), false)} />}
        {(active.kind === 'quiz' || active.kind === 'test') && assessment && <div className="assessment-layout">
          <AssessmentPage key={active.id} assessment={assessment} record={assessmentRecord} closed={active.kind === 'test'}
            earlier={earlierQuiz && earlierRecord?.attempts.length ? { assessment: earlierQuiz, record: earlierRecord } : undefined}
            onStart={startTest} onDraft={saveDraft} onSubmit={submitAssessment} onRead={openReading}
            onContinue={next && next.state !== 'locked' ? () => select(next.id) : undefined} nextLabel={next?.title} />
          <aside className="panel reading-index"><div className="panel-heading"><BookOpen size={16} /><h2>Chapter references</h2></div>
            <div className="study-aside"><p>{active.kind === 'test' ? 'Study before you start the closed-book attempt.' : 'Use the reading to check your reasoning.'}</p>
              <button className="button subtle" onClick={() => setReferencesOpen(true)}><FileText size={15} /> Readings and notes</button>
            </div>
          </aside>
        </div>}
        {quest?.kind === 'delve' && <div className="delve-layout">
          <Delve key={recordId} quest={quest} record={record} onFinish={round => updateRecord(recordId, item => ({
            ...item, completedAt: item.completedAt ?? Date.now(), delveRound: round, reviewedAt: item.reviewedAt ?? (round > 1 ? Date.now() : undefined),
          }))} />
          <div className="panel"><div className="panel-heading"><BookOpen size={16} /><h2>Review brief</h2></div><div className="feedback-body"><p>{quest.story}</p></div><WorldEffect quest={quest} record={record} /></div>
        </div>}
        {quest && quest.kind !== 'delve' && active.kind !== 'reading' && active.kind !== 'quiz' && <Suspense fallback={<div className="workspace-loading" role="status">Opening code workspace…</div>}>
          <QuestWorkspace key={active.id} quest={quest} record={record} phase={phase} mission={mission}
            independentBuild={independentBuild} regionRestored={path.restored} earlierDraft={earlierDraft}
            update={(change, redraw) => updateRecord(recordId, change, redraw)} onMap={() => openView('map')} onReferences={() => setReferencesOpen(true)}
            onNext={next && next.state !== 'locked' ? () => select(next.id) : undefined} nextLabel={next?.title} />
        </Suspense>}
        {active.kind !== 'reading' && active.kind !== 'quiz' && active.kind !== 'test' && next && <footer className="quest-footer chapter-footer">
          {next.state === 'locked' ? <span><LockKeyhole size={14} /> {next.title} · {next.reason}</span>
            : <button className="button subtle" onClick={() => select(next.id)}>Continue to {next.title}</button>}
        </footer>}
      </>}
      {view === 'map' && <>
        <div className="breadcrumbs"><Map size={14} /><span>World map</span></div>
        <section className="hero"><div className="hero-content"><div className="hero-kicker micro"><span className="gold-diamond" /> Python Campaign</div><h1>World Map</h1><p>{restored.length} of {paths.length} regions restored</p></div></section>
        <div className="chapter-map">{paths.map(item => <details key={item.chapter.id} className="panel chapter-card" open={item.chapter.id === chapter.id ? true : undefined}>
          <summary><span className="chapter-symbol">{item.restored ? <Flame size={21} /> : item.opened ? <Mountain size={21} /> : <LockKeyhole size={19} />}</span>
            <span><strong>{item.chapter.title}</strong><small>{item.restored ? 'Restored' : item.opened ? 'Available' : 'Locked'}</small></span><ChevronRight size={16} />
          </summary>
          <div className="chapter-card-body">
            <p>{item.restored ? item.chapter.effect : item.reason ?? item.chapter.summary}</p>
            {item.checkpoint && <p className="checkpoint-label">Founder checkpoint · Lesson 04.b</p>}
            <PathSteps path={item} active={active.id} open={select} />
          </div>
        </details>)}</div>
      </>}
      {view === 'ledger' && <>
        <div className="breadcrumbs"><BookOpen size={14} /><span>Guild ledger</span></div>
        <section className="hero"><div className="hero-content"><div className="hero-kicker micro"><span className="gold-diamond" /> Competencies</div><h1>Guild Ledger</h1><p>{independent.length} independent {independent.length === 1 ? 'demonstration' : 'demonstrations'}</p></div></section>
        <section className="panel ledger-panel">
          <div className="panel-heading"><Sparkles size={17} /><h2>Logic</h2></div>
          {paths.map(item => <div className="ledger-row" key={item.chapter.id}><div><strong>{item.chapter.title}</strong><small>{item.chapter.summary}</small></div><span>{item.restored ? 'Region restored' : item.opened ? 'In training' : 'Locked'}</span></div>)}
          {quests.filter(item => item.kind !== 'boss').map(item => {
            const state = progress.records[recordKey(item)]
            return <div className="ledger-row" key={item.id}><div><strong>{item.competency}</strong><small>{item.title}</small></div>
              <span>{state?.independentAt ? 'Demonstrated independently' : state?.reviewedAt ? 'Review complete' : state?.assisted ? 'Completed with help' : state?.completedAt ? 'Practice complete' : 'In training'}</span>
            </div>
          })}
          <div className="ledger-remaining"><span>Systems · Later in the campaign</span><span>Models · Later in the campaign</span></div>
        </section>
      </>}
    </main>

    {referencesOpen && <Dialog title="Chapter readings and notes" close={() => setReferencesOpen(false)}>
      <ChapterReferences chapter={chapter} notes={progress.notes[noteKey] ?? ''} onRead={openReading}
        canRead={id => path.steps.some(step => step.id === stepId('reading', id) && step.state !== 'locked')}
        onNotes={notes => update(value => ({ ...value, notes: { ...value.notes, [noteKey]: notes } }))} />
    </Dialog>}
    {settingsOpen && <Dialog title="Workspace settings" close={() => setSettingsOpen(false)}>
      <div className="settings-body">
        <label className="setting-row">High contrast <input type="checkbox" checked={settings.contrast} onChange={event => update(value => ({ ...value, settings: { ...value.settings, contrast: event.target.checked } }))} /></label>
        <label className="setting-row">Reduce motion <input type="checkbox" checked={settings.reducedMotion} onChange={event => update(value => ({ ...value, settings: { ...value.settings, reducedMotion: event.target.checked } }))} /></label>
        <label className="setting-row">Editor font size <select value={settings.fontSize} onChange={event => update(value => ({ ...value, settings: { ...value.settings, fontSize: Number(event.target.value) } }))} aria-label="Editor font size">
          {[12, 14, 16, 18, 20].map(size => <option value={size} key={size}>{size}px</option>)}
        </select></label>
        <section className="shortcut-list"><h3>Keyboard shortcuts</h3><div><span>Run program</span><kbd>Ctrl / Cmd + Enter</kbd></div><div><span>Test code</span><kbd>Ctrl / Cmd + Shift + Enter</kbd></div></section>
      </div>
    </Dialog>}
  </div>
}
