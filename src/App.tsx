import { lazy, Suspense, useCallback, useEffect, useRef, useState, type CSSProperties } from 'react'
import { BookOpen, BriefcaseBusiness, Check, ChevronRight, ClipboardList, Code2, Compass, Download, FileText, Flame, Gem, LockKeyhole, Map, MapPin, Menu, Mountain, Settings2, Shield, Upload } from 'lucide-react'
import { beginnerQuest, chapters, founderQuest, quests, learningContentData, type Chapter, type ConceptQuest } from './content'
import { abandonTest, assessmentKey, buildCampaign, chapterKey, earlierTestKey, independentBuildKey, progressBackup, quizKey, readProgressBackup, recordAssessment, recordKey, resolveStep, scoreAssessment, stateLabels, stepId, stepLabels, testKey, type ChapterPath, type Step, type StepKind } from './campaign'
import { AssessmentPage, ChapterReferences, ReadingPage } from './ChapterLearning'
import { Delve, WorldEffect } from './Learning'
import { loadProgress, restoreProgress, saveProgress, saveRecovery, type AssessmentDraft, type Progress, type QuestRecord, type Track } from './progress'
import { Dialog } from './Dialog'
import { localProgressEnabled } from './localProgress'
import { Demonstration, ReviewDesk } from './LearningWorkbench'
import { reviewAvailability, type LearningRecord } from './learning'

const QuestWorkspace = lazy(() => import('./QuestWorkspace').then(module => ({ default: module.QuestWorkspace })))
const blankRecord: QuestRecord = {}
const optional = (step: Step) => step.optional || step.kind === 'review'
const defaultStage = 'Python Foundations'
const stageOf = (chapter: Chapter) => chapter.stage ?? defaultStage
const stages = [...new Set(chapters.map(stageOf))]

type View = 'chapter' | 'map' | 'portfolio' | 'review'
type SaveState = 'saved' | 'saving' | 'browser-only' | 'unavailable'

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
  const nextGate = path.steps.find(step => step.state === 'locked')
  return <ol className={rail ? 'rail-steps' : 'chapter-steps'} aria-label={`${path.chapter.title} steps`}>
    {path.steps.map(step => <li key={step.id}>
      <button className={`path-step ${step.state}`} aria-disabled={step.state === 'locked'} onClick={() => { if (step.state !== 'locked') open(step.id) }}
        aria-describedby={step.reason ? `${rail ? 'rail' : 'map'}-${step.id}-reason` : undefined}
        aria-current={active === step.id ? 'step' : undefined} title={step.reason}>
        <span className="path-marker"><StepIcon step={step} /></span>
        <span className="path-step-text"><strong>{step.title}</strong>
          <span>{step.optional ? 'Optional · ' : step.title === stepLabels[step.kind] ? '' : `${stepLabels[step.kind]} · `}{stateLabels[step.state]}</span>
          {step.reason && <span id={`${rail ? 'rail' : 'map'}-${step.id}-reason`} className={!rail || step === nextGate ? 'lock-reason' : 'sr-only'}>{step.reason}</span>}
        </span>
      </button>
    </li>)}
  </ol>
}

const passedCount = (path: ChapterPath) => path.steps.filter(step => !optional(step) && step.state === 'passed').length
const requiredCount = (path: ChapterPath) => path.steps.filter(step => !optional(step)).length

async function downloadProject(quest: ConceptQuest, record: QuestRecord, independent: boolean) {
  const phase = independent ? 'transfer' : 'practice'
  const task = independent ? quest.transfer : quest.task
  const link = document.createElement('a')
  let blob: Blob
  if (task.project) {
    const { archiveProject } = await import('./projectArchive.mjs')
    const report = task.project.runReport?.filename
    const saved = Object.fromEntries(Object.entries(record.files?.[phase] ?? {}).filter(([file]) => file !== report))
    const archive = task.project.archive
    blob = new Blob([Uint8Array.from(archiveProject(archive, { ...task.project.assets, [task.filename]: task.starter, ...task.project.files, ...saved }))], { type: 'application/zip' })
    link.download = `${archive}.zip`
  } else {
    blob = new Blob([record.code?.[phase] ?? task.starter], { type: 'text/x-python' })
    link.download = task.filename
  }
  const url = URL.createObjectURL(blob)
  link.href = url
  link.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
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
  const [pendingImport, setPendingImport] = useState<{ progress: Progress; exportedAt?: number } | null>(null)
  const [backupMessage, setBackupMessage] = useState('')
  const [openDemonstration, setOpenDemonstration] = useState<string>()

  useEffect(() => {
    let mounted = true
    void loadProgress().then(value => {
      if (!mounted) return
      const start = new URLSearchParams(window.location.search).get('start')
      if (start === 'beginner' && !Object.keys(value.records).length && !Object.keys(value.readings).length && !Object.keys(value.assessments).length) {
        value = { ...value, active: stepId('reading', beginnerQuest), track: 'beginner', savedAt: Math.max(Date.now(), (value.savedAt ?? 0) + 1) }
        saveRecovery(value)
        void saveProgress(value).catch(() => {})
      }
      current.current = value
      setProgress(value)
    })
    const flush = () => {
      if (!current.current) return
      saveRecovery(current.current)
      void saveProgress(current.current, true).catch(() => {})
    }
    const onPageHide = (event: PageTransitionEvent) => {
      if (current.current?.activeTest) {
        const ended = { ...abandonTest(current.current), savedAt: Math.max(Date.now(), (current.current.savedAt ?? 0) + 1) }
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

  const update = useCallback((change: (value: Progress) => Progress, redraw = true, recoverImmediately = true) => {
    if (!current.current) return
    const changed = change(current.current)
    if (changed === current.current) return
    const next = { ...changed, savedAt: Math.max(Date.now(), (current.current.savedAt ?? 0) + 1) }
    current.current = next
    // Scroll position can be frequent; editor changes and earned credit save immediately.
    const recovery = recoverImmediately && saveRecovery(next)
    if (redraw) setProgress(next)
    setSaved('saving')
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => {
      void saveProgress(next).then(
        location => { if (current.current === next) setSaved(localProgressEnabled && location === 'browser' ? 'browser-only' : 'saved') },
        () => { if (current.current === next) setSaved(recovery ? 'saved' : 'unavailable') },
      )
    }, 150)
  }, [])

  function updateRecord(key: string, change: (record: QuestRecord) => QuestRecord, redraw = true) {
    update(value => ({ ...value, records: { ...value.records, [key]: change(value.records[key] ?? blankRecord) } }), redraw)
  }

  function updateLearning(id: string, change: (record: LearningRecord) => LearningRecord) {
    update(value => ({ ...value, learning: { ...value.learning, [id]: change(value.learning?.[id] ?? {}) } }))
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
  const resultKey = active.kind === 'quiz' && assessment ? quizKey(chapter, active, assessment) : active.kind === 'test' ? testKey(chapter) : key
  const assessmentRecord = progress.assessments[resultKey]
  const earlierAssessment = active.kind === 'quiz' ? active.cycle?.earlierQuiz : active.kind === 'test' ? chapter.earlierTest : undefined
  const earlierKey = active.kind === 'quiz' && earlierAssessment ? quizKey(chapter, active, earlierAssessment) : active.kind === 'test' ? earlierTestKey(chapter) : undefined
  const earlierRecord = earlierKey ? progress.assessments[earlierKey] : undefined
  const activeTest = progress.activeTest?.key === resultKey ? progress.activeTest : undefined
  const restored = paths.filter(item => item.restored)
  const demonstrations = Object.entries(progress.learning ?? {}).filter(([id, record]) => id.startsWith('demo:') && record.evidence)
  const dueReviews = learningContentData.reviews.filter(review => reviewAvailability(review, chapters, quests, progress).due).length
  const quizArchives = active.kind === 'quiz' ? (active.cycle?.quizHistory ?? []).map(old => ({ assessment: old, record: progress.assessments[quizKey(chapter, active, old)] })).filter(item => item.record?.attempts.length || item.record?.passed) : []
  const stageHue = stages.indexOf(stageOf(chapter)) * 37
  const theme = {
    'data-contrast': settings.contrast, 'data-reduced-motion': settings.reducedMotion,
    style: { '--editor-size': `${settings.fontSize}px`, '--reading-size': `${settings.readingSize ?? 16}px`, '--stage-hue': `${stageHue}deg` } as CSSProperties,
  }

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
    if (active.kind !== 'test' || progress?.assessments[resultKey]?.passed) return
    update(value => {
      if (value.activeTest) return value
      const variant = (value.assessments[resultKey]?.nextVariant ?? 0) % chapter.test.variants.length
      return { ...value, active: active.id, activeTest: { key: resultKey, variant } }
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
      if (active.kind === 'test' && (value.activeTest?.key !== resultKey || value.activeTest.variant !== draft.variant)) return value
      if (active.kind === 'quiz' && value.activeTest) return value
      return recordAssessment({ ...value, activeTest: undefined }, resultKey, {
        ...draft, at: Date.now(), score, result: score >= assessment.minimum ? 'passed' : 'failed',
      })
    })
    window.scrollTo(0, 0)
  }

  function exportProgress() {
    const blob = new Blob([progressBackup(progress!)], { type: 'application/json' })
    const link = document.createElement('a')
    const url = URL.createObjectURL(blob)
    link.href = url
    link.download = `broken-atlas-progress-${new Date().toISOString().slice(0, 10)}.json`
    link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    setBackupMessage('Backup downloaded.')
  }

  async function chooseImport(file: File) {
    setBackupMessage('')
    setPendingImport(null)
    try {
      if (file.size > 20 * 1024 * 1024) throw new Error('This file is too large to be a progress backup.')
      setPendingImport(readProgressBackup(await file.text()))
    } catch (error) {
      setBackupMessage(error instanceof SyntaxError ? 'This file is not valid JSON.' : error instanceof Error ? error.message : 'The backup could not be read.')
    }
  }

  function confirmImport() {
    if (!pendingImport) return
    const imported = restoreProgress(pendingImport.progress)
    update(() => imported)
    setPendingImport(null)
    setBackupMessage('Progress restored from the backup.')
    setView('chapter')
  }

  if (activeTest) return <div className="app test-shell" {...theme}>
    <header className="test-topbar"><div className="brand"><CompassMark /><span>The Broken Atlas</span></div><span><Shield size={16} /> Closed-book test</span></header>
    <main className="test-main" id="main">
      <p className="micro">{chapter.title}</p>
      <h1>Chapter test</h1>
      <AssessmentPage key={`${resultKey}-active-${activeTest.variant}`} assessment={chapter.test} record={assessmentRecord} active={activeTest}
        closed onSubmit={submitAssessment} onExit={endTest} />
    </main>
  </div>

  const phase = active.kind === 'transfer' || active.kind === 'mission-variant' ? 'transfer' : 'practice'
  const mission = active.kind === 'mission' || active.kind === 'mission-variant'
  const stepTitle = active.kind === 'reading' && quest && path.checkpoint ? quest.title : active.title
  const stepSummary = active.kind === 'reading' ? active.cycle!.reading.topic : quest?.competency ?? chapter.summary
  const stepIndex = path.steps.indexOf(active)
  const compactHero = active.kind !== 'reading'
  const coding = quest && quest.kind !== 'delve' && active.kind !== 'reading' && active.kind !== 'quiz'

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
        <button className={view === 'portfolio' ? 'current' : ''} aria-current={view === 'portfolio' ? 'page' : undefined} onClick={() => openView('portfolio')}><BriefcaseBusiness size={16} /><span>Portfolio</span></button>
        <button className={view === 'review' ? 'current' : ''} aria-current={view === 'review' ? 'page' : undefined} onClick={() => openView('review')}><Gem size={16} /><span>Review{dueReviews ? ` · ${dueReviews}` : ''}</span></button>
      </nav>
      <div className="top-actions">
        <div className={'save-status ' + saved} aria-live="polite" title={saved === 'browser-only' ? 'Browser copy saved. The automatic local file backup is temporarily unavailable.' : undefined}><span />{saved === 'saved' ? 'Saved locally' : saved === 'saving' ? 'Saving…' : saved === 'browser-only' ? 'Saved in browser' : 'Save unavailable'}</div>
        <button className="icon-button settings-button" aria-label="Settings" title="Settings" onClick={() => setSettingsOpen(true)}><Settings2 size={19} /></button>
      </div>
    </header>

    <aside className={'campaign ' + (sidebarOpen ? 'sidebar-open' : '')} aria-label="Campaign">
      <div className="rail-top">
        <div className="micro rail-kicker">{stageOf(chapter)}</div>
        <button className="region-nav" onClick={() => openView('map')}><span className="region-icon"><Mountain size={20} /></span><span><strong>{chapter.title}</strong><small>{path.restored ? 'Chapter restored' : `${passedCount(path)} of ${requiredCount(path)} steps passed`}</small></span><ChevronRight size={13} className="region-chevron" /></button>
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
        <div className="breadcrumbs"><button onClick={() => openView('map')}><MapPin size={14} /> {chapter.title}</button><ChevronRight size={13} /><span>{stepLabels[active.kind]}</span><ChevronRight size={13} />
          <span className={active.state === 'passed' ? 'success' : ''}>Step {stepIndex + 1} of {path.steps.length}{active.state === 'passed' ? ' · Passed' : ''}</span></div>
        <section className={'hero ' + (path.restored ? 'hero-restored ' : '') + (compactHero ? 'hero-compact' : '')} aria-labelledby="quest-title">
          <div className="hero-content">
            <div className="hero-kicker micro"><span className="gold-diamond" /> {quest?.number === '04.b' && !mission ? (path.checkpoint ? 'Founder checkpoint · Lesson 04.b' : 'Lesson 04.b') : stepLabels[active.kind]}</div>
            <h1 id="quest-title" tabIndex={-1}>{stepTitle}</h1>
            <p>{stepSummary}</p>
          </div>
          {quest && !compactHero && <div className="hero-label"><MapPin size={13} />{quest.location}{path.restored ? ' · Restored' : ''}</div>}
        </section>
        {path.checkpoint && active.id === stepId('reading', founderQuest) && !reading?.finished &&
          <div className="panel entry-guide">
            <p>New to programming? Begin with your first Python script at Ember Road.</p>
            <button className="button subtle" onClick={() => openTrack('beginner')}><BookOpen size={15} /> Start at Python zero</button>
          </div>}
        {active.kind === 'reading' && quest && active.cycle && <ReadingPage key={active.id} cycle={active.cycle} quest={quest as ConceptQuest}
          progress={progress} updateLearning={updateLearning}
          initialPosition={reading?.position ?? 0} targetSection={readingTarget} finished={Boolean(reading?.finished)} onQuiz={finishReading} onNotes={() => setReferencesOpen(true)}
          onPosition={position => update(value => ({ ...value, readings: { ...value.readings, [key]: { ...value.readings[key], position } } }), false, false)} />}
        {(active.kind === 'quiz' || active.kind === 'test') && assessment && <div className="assessment-layout">
          <AssessmentPage key={active.id} assessment={assessment} record={assessmentRecord} closed={active.kind === 'test'}
            archives={quizArchives}
            earlier={earlierAssessment && earlierRecord?.attempts.length ? { assessment: earlierAssessment, record: earlierRecord } : undefined}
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
        {coding && <Suspense fallback={<div className="workspace-loading" role="status">Opening code workspace…</div>}>
          <QuestWorkspace key={active.id} quest={quest} record={record} phase={phase} mission={mission}
            independentBuild={independentBuild} regionRestored={path.restored} earlierDraft={earlierDraft}
            update={(change, redraw) => updateRecord(recordId, change, redraw)} onMap={() => openView('map')} onReferences={() => setReferencesOpen(true)}
            onNext={next && next.state !== 'locked' ? () => select(next.id) : undefined} nextLabel={next?.title} />
        </Suspense>}
        {(quest?.kind === 'delve' || (coding && next?.state === 'locked')) && next && <footer className="quest-footer chapter-footer">
          {next.state === 'locked' ? <span><LockKeyhole size={14} /> {next.title} · {next.reason}</span>
            : <button className="button subtle" onClick={() => select(next.id)}>Continue to {next.title}</button>}
        </footer>}
      </>}
      {view === 'map' && <>
        <div className="breadcrumbs"><Map size={14} /><span>World map</span></div>
        <section className="hero hero-compact"><div className="hero-content"><div className="hero-kicker micro"><span className="gold-diamond" /> Python to applied AI</div><h1>World Map</h1><p>{restored.length} of {paths.length} regions restored</p></div></section>
        {stages.map(stage => {
          const stagePaths = paths.filter(item => stageOf(item.chapter) === stage)
          const stageRestored = stagePaths.filter(item => item.restored).length
          return <section className="map-stage" key={stage} aria-labelledby={`stage-${stages.indexOf(stage)}`}>
            <div className="map-stage-heading"><h2 id={`stage-${stages.indexOf(stage)}`}>{stage}</h2><span>{stageRestored} / {stagePaths.length} restored</span></div>
            <div className="chapter-map">{stagePaths.map(item => <details key={item.chapter.id} className="panel chapter-card" open={item.chapter.id === chapter.id ? true : undefined}>
              <summary><span className="chapter-symbol">{item.restored ? <Flame size={21} /> : item.opened ? <Mountain size={21} /> : <LockKeyhole size={19} />}</span>
                <span><strong>{item.chapter.title}</strong><small>{item.restored ? 'Restored' : item.opened ? `${passedCount(item)} of ${requiredCount(item)} steps passed` : 'Locked'}</small></span><ChevronRight size={16} />
              </summary>
              <div className="chapter-card-body">
                <p>{item.restored ? item.chapter.effect : item.reason ?? item.chapter.summary}</p>
                {item.checkpoint && <p className="checkpoint-label">Founder checkpoint · Lesson 04.b</p>}
                <PathSteps path={item} active={active.id} open={select} />
              </div>
            </details>)}</div>
          </section>
        })}
      </>}
      {view === 'portfolio' && <>
        <div className="breadcrumbs"><BriefcaseBusiness size={14} /><span>Portfolio</span></div>
        <section className="hero hero-compact"><div className="hero-content"><div className="hero-kicker micro"><span className="gold-diamond" /> Evidence</div><h1>Portfolio</h1><p>{restored.length} chapter builds completed · {demonstrations.length} change demonstrations recorded</p></div></section>
        <p className="portfolio-intro">Build completion means the course checks passed and you submitted a self-reviewed explanation. A separate demonstration records checked code for a fresh requirement change, a project walkthrough, elapsed time, and help disclosure. The app cannot certify whether work was unaided or judge the walkthrough’s quality.</p>
        <div className="portfolio-list">{paths.map(item => {
          const missionStep = item.steps.find(step => step.kind === 'mission')!
          const buildStep = item.steps.find(step => step.kind === 'mission-variant')!
          const missionQuest = missionStep.quest as ConceptQuest
          const missionRecord = progress.records[recordKey(missionQuest)] ?? blankRecord
          const buildRecord = progress.records[independentBuildKey(missionQuest)] ?? blankRecord
          const evidence = progress.learning?.[`demo:${item.chapter.id}`]?.evidence
          const status = evidence ? evidence.helpUsed ? 'Demonstration recorded · with help' : 'Demonstration recorded · no help, self-reported'
            : buildStep.state === 'passed' ? 'Build completed · explanation self-reviewed' : missionStep.state === 'passed' ? 'Mission passed · independent build open'
            : item.opened ? 'In training' : 'Locked'
          const prompts = item.chapter.interview ?? []
          const answered = prompts.filter((_, index) => progress.notes[`interview:${item.chapter.id}:${index}`]?.trim()).length
          return <article className="panel portfolio-card" key={item.chapter.id}>
            <div className="portfolio-head">
              <div><span className="micro">{stageOf(item.chapter)}</span><h2>{missionQuest.title}</h2><p>{item.chapter.title} · {missionQuest.competency}</p></div>
              <span className={'portfolio-status ' + (buildStep.state === 'passed' ? 'success' : '')}>{status}</span>
            </div>
            <div className="portfolio-actions">
              <button className="button subtle" disabled={missionStep.state === 'locked'} onClick={() => select(missionStep.id)}><Code2 size={15} /> Open mission</button>
              <button className="button subtle" disabled={buildStep.state === 'locked'} onClick={() => select(buildStep.id)}><Shield size={15} /> Open independent build</button>
              {missionRecord.completedAt && <button className="button subtle" onClick={() => void downloadProject(missionQuest, missionRecord, false)}><Download size={15} /> Mission files</button>}
              {buildRecord.independentAt && <button className="button subtle" onClick={() => void downloadProject(missionQuest, buildRecord, true)}><Download size={15} /> Independent build files</button>}
              <button className="button subtle" disabled={buildStep.state !== 'passed'} onClick={() => setOpenDemonstration(openDemonstration === item.chapter.id ? undefined : item.chapter.id)}>
                {openDemonstration === item.chapter.id ? 'Close demonstration' : 'Demonstrate a change'}
              </button>
            </div>
            {openDemonstration === item.chapter.id && buildStep.state === 'passed' && <Demonstration key={item.chapter.id} chapter={item.chapter.id} progress={progress} update={updateLearning} />}
            {prompts.length > 0 && <details className="interview">
              <summary>Interview walkthrough · {answered} of {prompts.length} answered</summary>
              {prompts.map((prompt, index) => {
                const id = `interview-${item.chapter.id}-${index}`
                const noteId = `interview:${item.chapter.id}:${index}`
                return <div className="reflection" key={id}>
                  <label htmlFor={id}>{prompt}</label>
                  <textarea id={id} defaultValue={progress.notes[noteId] ?? ''} maxLength={4000}
                    onChange={event => { const value = event.target.value; update(state => ({ ...state, notes: { ...state.notes, [noteId]: value } })) }} />
                </div>
              })}
            </details>}
            <details className="competencies"><summary>Skills practiced</summary><ul>
              {item.steps.filter(step => step.quest && (step.kind === 'practice' || step.kind === 'exercise')).map(step => {
                const state = progress.records[recordKey(step.quest!)]
                return <li key={step.id}><span>{step.quest!.competency}</span><small>{state?.independentAt ? 'Fresh problem completed' : state?.assisted ? 'Completed with help' : state?.completedAt ? 'Practice complete' : 'Not yet'}</small></li>
              })}
            </ul></details>
          </article>
        })}</div>
      </>}
      {view === 'review' && <ReviewDesk progress={progress} update={updateLearning} openSource={id => {
        const source = chapters.find(chapter => chapter.id === id)
        if (source) select(stepId('reading', source.cycles[0].quest))
      }} />}
    </main>

    {referencesOpen && <Dialog title="Chapter readings and notes" close={() => setReferencesOpen(false)}>
      <ChapterReferences chapter={chapter} notes={progress.notes[noteKey] ?? ''} onRead={openReading}
        canRead={id => path.steps.some(step => step.id === stepId('reading', id) && step.state !== 'locked')}
        onNotes={notes => update(value => ({ ...value, notes: { ...value.notes, [noteKey]: notes } }))} />
    </Dialog>}
    {settingsOpen && <Dialog title="Workspace settings" close={() => { setSettingsOpen(false); setPendingImport(null); setBackupMessage('') }}>
      <div className="settings-body">
        <label className="setting-row">High contrast <input type="checkbox" checked={settings.contrast} onChange={event => update(value => ({ ...value, settings: { ...value.settings, contrast: event.target.checked } }))} /></label>
        <label className="setting-row">Reduce motion <input type="checkbox" checked={settings.reducedMotion} onChange={event => update(value => ({ ...value, settings: { ...value.settings, reducedMotion: event.target.checked } }))} /></label>
        <label className="setting-row">Reading text size <select value={settings.readingSize ?? 16} onChange={event => update(value => ({ ...value, settings: { ...value.settings, readingSize: Number(event.target.value) } }))}>
          {[15, 16, 18, 20].map(size => <option value={size} key={size}>{size}px</option>)}
        </select></label>
        <label className="setting-row">Editor font size <select value={settings.fontSize} onChange={event => update(value => ({ ...value, settings: { ...value.settings, fontSize: Number(event.target.value) } }))}>
          {[12, 14, 16, 18, 20].map(size => <option value={size} key={size}>{size}px</option>)}
        </select></label>
        <section className="backup-section">
          <h3>Progress backup</h3>
          <p>{localProgressEnabled
            ? 'Progress saves automatically in your browser and to .atlas-local/progress.json on this computer. Restart start.py to resume your latest work. Keep downloaded backups before moving or deleting the project.'
            : 'Progress is stored in this browser. Download a backup regularly, especially before clearing site data.'}</p>
          <div className="dialog-buttons">
            <button className="button subtle" onClick={exportProgress}><Download size={15} /> Download backup</button>
            <label className="button subtle file-button"><Upload size={15} /> Restore from file
              <input type="file" accept=".json,application/json" className="sr-only" onChange={event => {
                const file = event.currentTarget.files?.[0]
                event.currentTarget.value = ''
                if (file) void chooseImport(file)
              }} />
            </label>
          </div>
          {pendingImport && <div className="import-confirm" role="alert">
            <p>Replace all progress in this browser with the backup{pendingImport.exportedAt ? ` from ${new Date(pendingImport.exportedAt).toLocaleString()}` : ''}? Download a backup of your current progress first if you might need it.</p>
            <div className="dialog-buttons"><button className="button subtle" onClick={() => setPendingImport(null)}>Cancel</button><button className="button primary" onClick={confirmImport}>Replace progress</button></div>
          </div>}
          {backupMessage && <p role="status" className="muted">{backupMessage}</p>}
        </section>
        <section className="shortcut-list"><h3>Keyboard shortcuts</h3><div><span>Run program</span><kbd>Ctrl / Cmd + Enter</kbd></div><div><span>Test code</span><kbd>Ctrl / Cmd + Shift + Enter</kbd></div><div><span>Indent in editor</span><kbd>Tab</kbd></div><div><span>Leave the editor</span><kbd>Esc, then Tab</kbd></div></section>
      </div>
    </Dialog>}
  </div>
}
