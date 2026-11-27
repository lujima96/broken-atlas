import { useCallback, useEffect, useRef, useState } from 'react'
import {
  BookOpen, Braces, Check, ChevronDown, ChevronUp, CircleHelp, Code2, Copy, Download, FileCode2, FileText,
  FlaskConical, Lightbulb, Map, PanelLeftClose, PanelLeftOpen, Play, RotateCcw, Shield, Terminal, X,
} from 'lucide-react'
import { Dialog } from './Dialog'
import { type CodingQuest, solutions } from './content'
import { Editor, type EditorHandle } from './Editor'
import { Brief, Choice, DiagnosticView, Hints, Tests, WorldEffect } from './Learning'
import type { Attempt, Phase, QuestRecord } from './progress'
import { executePython, subscribeRuntime, warmPython, type ExecutionResult, type RunMode, type RuntimeState } from './runner'

const tabs = [
  { name: 'Tests', icon: FlaskConical },
  { name: 'Hints', icon: Lightbulb },
  { name: 'Explanation', icon: CircleHelp },
  { name: 'World', icon: Map },
] as const

type Tab = typeof tabs[number]['name']
type MobilePane = 'brief' | 'editor' | 'feedback'
type Modal = 'reset' | 'solution'

interface Props {
  quest: CodingQuest
  record: QuestRecord
  phase: Phase
  mission: boolean
  update: (change: (record: QuestRecord) => QuestRecord, redraw?: boolean) => void
  onMap: () => void
  onReferences: () => void
  onNext?: () => void
  nextLabel?: string
  onVariant?: () => void
}

export function QuestWorkspace({ quest, record, phase, mission, update, onMap, onReferences, onNext, nextLabel, onVariant }: Props) {
  const task = phase === 'transfer' && quest.kind !== 'exercise' ? quest.transfer : quest.task
  const [tab, setTab] = useState<Tab>('Tests')
  const [mobilePane, setMobilePane] = useState<MobilePane>(() => window.matchMedia('(max-width: 980px)').matches ? 'brief' : 'editor')
  const [briefCollapsed, setBriefCollapsed] = useState(false)
  const [runtime, setRuntime] = useState<RuntimeState>('idle')
  const [busy, setBusy] = useState<RunMode | null>(null)
  const operating = useRef(false)
  const [testResult, setTestResult] = useState<ExecutionResult | null>(null)
  const [stale, setStale] = useState(false)
  const [consoleResult, setConsoleResult] = useState<ExecutionResult | null>(null)
  const [consoleError, setConsoleError] = useState('')
  const [consoleOpen, setConsoleOpen] = useState(false)
  const [modal, setModal] = useState<Modal | null>(null)
  const [solution, setSolution] = useState<string | null>(null)
  const [editorRevision, setEditorRevision] = useState(0)
  const [copied, setCopied] = useState(false)
  const [explanationChecked, setExplanationChecked] = useState(false)
  const [reflectionConfirmed, setReflectionConfirmed] = useState(false)
  const [reflection, setReflection] = useState(record.reflection?.[phase] ?? '')
  const startingCode = record.code?.[phase] ?? task.starter
  const code = useRef(startingCode)
  const tested = useRef<string | null>(null)
  const editor = useRef<EditorHandle>(null)
  const alive = useRef(true)

  useEffect(() => {
    alive.current = true
    void warmPython().catch(() => {})
    const unsubscribe = subscribeRuntime(setRuntime)
    return () => { alive.current = false; unsubscribe() }
  }, [])

  const onEditorChange = useCallback((value: string) => {
    code.current = value
    if (tested.current !== null) setStale(tested.current !== value)
    update(item => ({ ...item, code: { ...item.code, [phase]: value } }), false)
  }, [phase, update])

  function clearResult() {
    tested.current = null
    setExplanationChecked(false)
    setReflectionConfirmed(false)
    setTestResult(null)
    setStale(false)
    setConsoleResult(null)
    setConsoleError('')
    setConsoleOpen(false)
    editor.current?.mark(null)
  }

  async function run(mode: RunMode) {
    if (operating.current) return
    operating.current = true
    setBusy(mode)
    setConsoleError('')
    editor.current?.mark(null)
    const submitted = code.current
    if (mode === 'test') {
      setTab('Tests')
      setExplanationChecked(false)
      tested.current = null
      setTestResult(null)
      setStale(false)
    }
    const started = Date.now()
    function recordAttempt(entry: Omit<Attempt, 'at' | 'mode' | 'phase'>) {
      update(item => ({ ...item, attempts: [...(item.attempts ?? []).slice(-19), { ...entry, at: Date.now(), mode, phase }] }))
    }
    try {
      const result = await executePython(task, submitted, mode)
      recordAttempt({
        passed: result.cases.filter(test => test.status === 'pass').length,
        total: mode === 'test' ? task.cases.length : 0,
        duration: result.duration,
        result: result.diagnostic || result.cases.some(test => test.diagnostic) ? 'error' : 'finished',
      })
      if (!alive.current) return
      setConsoleResult(result)
      const diagnostic = result.diagnostic ?? result.cases.find(test => test.diagnostic)?.diagnostic
      if (diagnostic && code.current === submitted) editor.current?.mark(diagnostic.line)
      setConsoleOpen(Boolean(mode === 'run' || diagnostic || result.stdout))
      if (mode === 'test') {
        tested.current = submitted
        setStale(code.current !== submitted)
        setTestResult(result)
        if (window.matchMedia('(max-width: 980px)').matches) {
          setMobilePane('feedback')
          window.requestAnimationFrame(() => document.getElementById('feedback-heading')?.focus())
        }
      }
    } catch (error) {
      recordAttempt({ passed: 0, total: mode === 'test' ? task.cases.length : 0, duration: Date.now() - started, result: 'error' })
      if (!alive.current) return
      setConsoleResult(null)
      setConsoleError(error instanceof Error ? error.message : String(error))
      setConsoleOpen(true)
    } finally {
      operating.current = false
      if (alive.current) setBusy(null)
    }
  }

  useEffect(() => {
    function shortcut(event: KeyboardEvent) {
      if (event.key !== 'Enter' || !(event.ctrlKey || event.metaKey) || document.querySelector('dialog[open]')) return
      event.preventDefault()
      void run(event.shiftKey ? 'test' : 'run')
    }
    window.addEventListener('keydown', shortcut)
    return () => window.removeEventListener('keydown', shortcut)
  })

  const jump = (line: number) => {
    setMobilePane('editor')
    window.requestAnimationFrame(() => editor.current?.jump(line))
  }

  function reset(restore = false) {
    const replacement = restore ? record.backup?.[phase] : task.starter
    if (replacement === undefined) return
    const previous = code.current
    code.current = replacement
    update(item => ({
      ...item,
      code: { ...item.code, [phase]: replacement },
      backup: { ...item.backup, [phase]: previous },
    }))
    clearResult()
    setEditorRevision(value => value + 1)
    setModal(null)
    setMobilePane('editor')
    window.requestAnimationFrame(() => editor.current?.focus())
  }

  async function revealSolution() {
    const load = solutions[`../../authoring/solutions/${quest.id}-practice.py`]
    if (!load) return
    try {
      const content = await load()
      update(item => ({ ...item, solutionSeen: true }))
      setSolution(content)
    } catch {
      setSolution('The worked solution could not be loaded. Close this dialog and try again.')
    }
  }

  function exportCode() {
    const link = document.createElement('a')
    const url = URL.createObjectURL(new Blob([code.current], { type: 'text/x-python' }))
    link.href = url
    link.download = task.filename
    link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  const passed = Boolean(testResult && testResult.cases.length === task.cases.length && testResult.cases.every(item => item.status === 'pass'))
  const eligible = passed && !stale
  const completed = phase === 'practice' ? record.completedAt : record.independentAt
  const diagnostic = consoleResult?.diagnostic ?? consoleResult?.cases.find(test => test.diagnostic)?.diagnostic
  const recentChecks = (record.attempts ?? []).filter(attempt => attempt.mode === 'test' && attempt.phase === phase).slice(-5).reverse()
  const runFailures = record.attempts?.filter(attempt => attempt.mode === 'test' && attempt.phase === 'practice' && attempt.passed < attempt.total).length ?? 0

  function explain() {
    if (tested.current !== code.current || !eligible) return
    update(item => phase === 'practice'
      ? { ...item, completedAt: item.completedAt ?? Date.now(), assisted: item.completedAt ? item.assisted : Boolean(item.hints || item.solutionSeen) }
      : { ...item, independentAt: item.independentAt ?? Date.now() })
  }

  return <>
    <div className="mobile-tabs" role="group" aria-label="Quest panels">
      {(['brief', 'editor', 'feedback'] as const).map(pane => <button key={pane} aria-pressed={mobilePane === pane} onClick={() => setMobilePane(pane)}>{pane}</button>)}
    </div>
    {phase === 'transfer' && <div className="transfer-banner"><Shield size={17} /><span>Independent problem · Readings and notes available</span></div>}
    <div className={'workspace ' + (briefCollapsed ? 'brief-collapsed' : '')} data-mobile-pane={mobilePane}>
      <section className="panel brief-panel" aria-label="Quest brief">
        <div className="panel-heading">
          <BookOpen size={17} /><h2>Quest brief</h2>
          <button className="icon-button collapse-brief" aria-label="Collapse brief" onClick={() => setBriefCollapsed(true)}><PanelLeftClose size={16} /></button>
        </div>
        {phase === 'practice' && <p className="story">{quest.story}</p>}
        <div className="workspace-references"><button className="text-button" onClick={onReferences}><FileText size={15} /> Chapter readings and notes</button>
          {mission && <a href="https://docs.python.org/3/tutorial/" target="_blank" rel="noreferrer">Python documentation</a>}
        </div>
        <Brief task={task} mission={mission} />
      </section>

      <section className="panel code-panel" aria-label="Code workspace">
        <div className="panel-heading code-heading">
          {briefCollapsed && <button className="icon-button expand-brief" aria-label="Expand brief" onClick={() => setBriefCollapsed(false)}><PanelLeftOpen size={16} /></button>}
          <Code2 size={18} /><h2>Code workspace</h2><span className="language"><span /> Python 3</span>
        </div>
        <div className="file-bar">
          <div className="file-tab"><FileCode2 size={15} /><span>{task.filename}</span></div>
          <div className="file-actions">
            {copied && <span className="copy-status" role="status">Copied</span>}
            <button className="icon-button" title="Copy code" aria-label="Copy code" onClick={async () => {
              try { await navigator.clipboard.writeText(code.current); setCopied(true); window.setTimeout(() => setCopied(false), 1500) }
              catch { exportCode() }
            }}><Copy size={15} /></button>
            <button className="icon-button" title="Download code" aria-label="Download code" onClick={exportCode}><Download size={15} /></button>
            <button className="icon-button" title="Reset code" aria-label="Reset code" disabled={Boolean(busy)} onClick={() => setModal('reset')}><RotateCcw size={15} /></button>
          </div>
        </div>
        <span id="editor-help" className="sr-only">Control or Command plus Enter runs the program. Add Shift to run the tests. Tab moves to the next control.</span>
        <Editor key={`${phase}-${editorRevision}`} ref={editor} initialCode={startingCode} onChange={onEditorChange} />
        <div className="editor-status"><span><Braces size={13} /> Python</span><span>Spaces: 4</span><span>UTF-8</span></div>
        <div className="run-bar">
          <button className="button subtle" onClick={() => { setMobilePane('editor'); setConsoleOpen(!consoleOpen) }} aria-expanded={consoleOpen}><Terminal size={16} /> <span>Console</span>{consoleOpen ? <ChevronDown size={12} /> : <ChevronUp size={12} />}</button>
          <div className="run-actions"><button className="button subtle" onClick={() => void run('run')} disabled={Boolean(busy)} title="Run program (Ctrl / Cmd + Enter)"><Play size={14} />{busy === 'run' ? 'Running…' : 'Run'}</button>
          <button className="button primary" onClick={() => void run('test')} disabled={Boolean(busy)} title="Run tests (Ctrl / Cmd + Shift + Enter)"><FlaskConical size={15} />{busy === 'test' ? 'Testing…' : 'Run tests'}</button></div>
        </div>
        {consoleOpen && <div className="console" role="region" aria-label="Console output">
          <div className="console-head"><Terminal size={14} /> Output <button className="icon-button" onClick={() => setConsoleOpen(false)} aria-label="Close console"><X size={14} /></button></div>
          <div className="console-content" aria-live="polite">
            {consoleError && <p className="error">{consoleError}</p>}
            {diagnostic && <DiagnosticView diagnostic={diagnostic} jump={jump} />}
            {consoleResult?.stdout && <pre>{consoleResult.stdout}</pre>}
            {!consoleError && !diagnostic && !consoleResult?.stdout && <p>{consoleResult ? 'Finished with no console output.' : 'Run your code to see its output here.'}</p>}
          </div>
        </div>}
        <div className="runtime-status" role="status"><span className={runtime} />{runtime === 'ready' ? 'Python runtime ready' : runtime === 'loading' ? 'Starting Python runtime…' : runtime === 'error' ? 'Python unavailable. Run to retry.' : 'Python starts on demand.'}</div>
      </section>

      <section className="panel feedback-panel" aria-label="Feedback">
        <div className="panel-heading"><FlaskConical size={17} /><h2 id="feedback-heading" tabIndex={-1}>Feedback</h2></div>
        <div className="feedback-tabs" role="group" aria-label="Feedback views">{tabs.map(({ name, icon: Icon }) =>
          <button key={name} aria-pressed={tab === name} onClick={() => setTab(name)} title={name}><Icon size={15} /><span>{name}</span></button>
        )}</div>
        {tab === 'Tests' && <>
          <Tests task={task} result={testResult} busy={busy === 'test'} jump={jump} />
          {stale && <p className="stale-note">Code changed. Rerun tests to verify this version.</p>}
          {eligible && <button className="text-button feedback-link" onClick={() => setTab('Explanation')}>Continue to explanation <ChevronDown size={14} /></button>}
          {recentChecks.length > 0 && <details className="history"><summary>Recent checks <ChevronDown size={13} /></summary><ul>{recentChecks.map((attempt, index) => <li key={attempt.at + ':' + index}><span>{attempt.result === 'error' ? 'Error' : `${attempt.passed} / ${attempt.total} passed`}</span><time dateTime={new Date(attempt.at).toISOString()}>{new Date(attempt.at).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}</time></li>)}</ul></details>}
          {!eligible && runFailures >= 2 && phase === 'practice' && <button className="text-button feedback-link" onClick={() => setTab('Hints')}><Lightbulb size={15} /> Open hint ladder</button>}
        </>}
        {tab === 'Hints' && <Hints quest={quest} phase={phase} record={record}
          onHint={() => update(item => ({ ...item, hints: Math.min(3, (item.hints ?? 0) + 1) }))}
          onSolution={() => { setSolution(null); setModal('solution') }} />}
        {tab === 'Explanation' && <div className="feedback-body explanation-body">
          {completed && <div className="completion"><Check size={18} /><strong>{phase === 'transfer' ? 'Independent mastery recorded' : record.assisted ? 'Completed with help' : mission ? 'Mission passed' : 'Practice passed'}</strong></div>}
          {!completed && (eligible ? <>
            <Choice key={phase} question={task.explanation} onCorrect={task.reflectionPrompt ? () => setExplanationChecked(true) : explain} />
            {task.reflectionPrompt && <div className="reflection">
              <label htmlFor="reflection">{task.reflectionPrompt}</label>
              <textarea id="reflection" value={reflection} maxLength={2500} onChange={event => {
                const value = event.target.value
                setReflection(value)
                setReflectionConfirmed(false)
                update(item => ({ ...item, reflection: { ...item.reflection, [phase]: value } }), false)
              }} />
              <label className="reflection-check"><input type="checkbox" checked={reflectionConfirmed} onChange={event => setReflectionConfirmed(event.target.checked)} /> My explanation includes the requested trace or example.</label>
              <button className="button primary" onClick={explain} disabled={!explanationChecked || !reflection.trim() || !reflectionConfirmed}>Record completion</button>
            </div>}
          </> : <p className="feedback-note">Pass the visible cases with your current code to open the explanation check.</p>)}
          {completed && <div className="completion-actions">
            {onNext && <button className="button primary" onClick={onNext}>Continue to {nextLabel}</button>}
            {onVariant && !record.independentAt && <button className="button subtle" onClick={onVariant}>Start independent variant</button>}
          </div>}
        </div>}
        {tab === 'World' && (mission ? <WorldEffect quest={quest} record={record}>
          <button className="button subtle" onClick={onMap}><Map size={15} /> Open world map</button>
        </WorldEffect> : <div className="feedback-body"><p>Pass the chapter’s final mission to restore this region.</p><button className="button subtle" onClick={onMap}><Map size={15} /> Open world map</button></div>)}
      </section>
    </div>

    {modal === 'reset' && <Dialog title="Reset code" close={() => setModal(null)}>
      <div className="dialog-body"><p>Replace this file with the starter. Your current code will be kept as a backup.</p><div className="dialog-buttons">
      {record.backup?.[phase] !== undefined && <button className="button subtle" onClick={() => reset(true)}>Restore backup</button>}
      <button className="button primary" onClick={() => reset()}>Restore starter</button></div></div>
    </Dialog>}
    {modal === 'solution' && <Dialog title="Worked solution" close={() => setModal(null)}>
      <div className="dialog-body">{solution === null ? <><p>Reviewing this solution records the practice as assisted. The independent variant is still available after practice.</p>
      <button className="button primary" onClick={() => void revealSolution()}>Reveal solution</button></> : <pre className="example">{solution}</pre>}</div>
    </Dialog>}
  </>
}
