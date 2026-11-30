import { useEffect, useRef, useState } from 'react'
import {
  BookOpen, Braces, Check, ChevronDown, ChevronUp, CircleHelp, Code2, Copy, Download, FileCode2, FileText,
  FlaskConical, Lightbulb, Map, PanelLeftClose, PanelLeftOpen, Play, RotateCcw, Shield, Terminal, X,
} from 'lucide-react'
import { Dialog } from './Dialog'
import { type CodingQuest, projectSolutions, solutions } from './content'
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
type Modal = 'reset' | 'solution' | 'assets'

interface Props {
  quest: CodingQuest
  record: QuestRecord
  phase: Phase
  mission: boolean
  independentBuild: boolean
  regionRestored: boolean
  earlierDraft?: QuestRecord
  update: (change: (record: QuestRecord) => QuestRecord, redraw?: boolean) => void
  onMap: () => void
  onReferences: () => void
  onNext?: () => void
  nextLabel?: string
}

export function QuestWorkspace({ quest, record, phase, mission, independentBuild, regionRestored, earlierDraft, update, onMap, onReferences, onNext, nextLabel }: Props) {
  const task = phase === 'transfer' && quest.kind !== 'exercise' ? quest.transfer : quest.task
  const assets = task.project?.assets
  const report = task.project?.runReport
  const starters = { [task.filename]: task.starter, ...task.project?.files }
  const files = Object.keys(starters)
  const editable = independentBuild
    ? files.filter(file => file === 'README.md' || task.independentFiles?.includes(file))
    : files
  const provided = independentBuild
    ? { ...assets, ...Object.fromEntries(files.filter(file => !editable.includes(file)).map(file => [file, starters[file]])) }
    : assets ?? {}
  const providedFiles = Object.keys(provided)
  const [assetFile, setAssetFile] = useState(providedFiles[0] ?? '')
  const [tab, setTab] = useState<Tab>(() => (phase === 'practice' ? record.completedAt : record.independentAt) ? 'Explanation' : 'Tests')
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
  const [solution, setSolution] = useState<Record<string, string> | null>(null)
  const [solutionFile, setSolutionFile] = useState('')
  const [editorRevision, setEditorRevision] = useState(0)
  const [copied, setCopied] = useState(false)
  const [explanationChecked, setExplanationChecked] = useState(false)
  const [reflectionConfirmed, setReflectionConfirmed] = useState(false)
  const [reflection, setReflection] = useState(record.reflection?.[phase] ?? '')
  const [reportError, setReportError] = useState('')
  const rememberedFile = record.activeFile?.[phase]
  const [filename, setFilename] = useState(rememberedFile && editable.includes(rememberedFile) ? rememberedFile : editable[0])
  const sources = useRef({ ...starters, ...(task.project ? record.files?.[phase] : { [task.filename]: record.code?.[phase] ?? task.starter }) })
  const earlierFiles = task.project ? earlierDraft?.files?.transfer : earlierDraft?.code?.transfer !== undefined
    ? { [task.filename]: earlierDraft.code.transfer } : undefined
  const tested = useRef<Record<string, string> | null>(null)
  const diagnosed = useRef<Record<string, string> | null>(null)
  const [jumpTarget, setJumpTarget] = useState<{ file: string; line: number } | null>(null)
  const backup = task.project ? record.fileBackups?.[phase]?.[filename] : record.backup?.[phase]
  const editor = useRef<EditorHandle>(null)
  const alive = useRef(true)

  useEffect(() => {
    alive.current = true
    void warmPython().catch(() => {})
    const unsubscribe = subscribeRuntime(setRuntime)
    return () => { alive.current = false; unsubscribe() }
  }, [])

  function writeFile(value: string, keepBackup = false) {
    const previous = sources.current[filename]
    const next = { ...sources.current, [filename]: value }
    sources.current = next
    if (task.project) {
      update(item => ({
        ...item,
        files: { ...item.files, [phase]: next },
        fileBackups: keepBackup ? { ...item.fileBackups, [phase]: { ...item.fileBackups?.[phase], [filename]: previous } } : item.fileBackups,
      }), keepBackup)
    } else {
      update(item => ({
        ...item, code: { ...item.code, [phase]: value },
        backup: keepBackup ? { ...item.backup, [phase]: previous } : item.backup,
      }), keepBackup)
    }
  }

  const onEditorChange = (value: string) => {
    writeFile(value)
    if (tested.current) setStale(tested.current !== sources.current)
  }

  function openFile(file: string) {
    setFilename(file)
    update(item => ({ ...item, activeFile: { ...item.activeFile, [phase]: file } }), false)
  }

  useEffect(() => {
    if (jumpTarget?.file === filename) {
      editor.current?.jump(jumpTarget.line)
      setJumpTarget(null)
    }
  }, [filename, jumpTarget])

  function clearResult() {
    tested.current = null
    diagnosed.current = null
    setExplanationChecked(false)
    setReflectionConfirmed(false)
    setTestResult(null)
    setStale(false)
    setConsoleResult(null)
    setConsoleError('')
    setConsoleOpen(false)
    editor.current?.mark(null)
  }

  async function importReport(file: File) {
    if (!report) return
    setReportError('')
    try {
      if (file.size > 128 * 1024) throw new Error('Choose the small JSON report from the project output folder.')
      const text = await file.text()
      const data: unknown = JSON.parse(text)
      if (!data || typeof data !== 'object' || Array.isArray(data)) throw new Error('Choose the JSON report from the project output folder.')
      if (!alive.current) return
      const next = { ...sources.current, [report.filename]: text }
      sources.current = next
      update(item => ({ ...item, files: { ...item.files, [phase]: next } }))
      clearResult()
    } catch (error) {
      if (!alive.current) return
      setReportError(error instanceof SyntaxError ? 'This file is not valid JSON. Import the report generated by the local project.'
        : error instanceof Error ? error.message : 'The run report could not be read.')
    }
  }

  async function run(mode: RunMode) {
    if (operating.current) return
    operating.current = true
    setBusy(mode)
    setConsoleError('')
    editor.current?.mark(null)
    const submitted = sources.current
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
      const result = await executePython(task, submitted[task.filename], mode, {
        files: task.project ? submitted : undefined,
        sample: mode === 'run' && Boolean(task.entry),
      })
      recordAttempt({
        passed: result.cases.filter(test => test.status === 'pass').length,
        total: mode === 'test' ? task.cases.length : 0,
        duration: result.duration,
        result: result.diagnostic || result.cases.some(test => test.diagnostic) ? 'error' : 'finished',
      })
      if (!alive.current) return
      diagnosed.current = submitted
      setConsoleResult(result)
      const diagnostic = result.diagnostic ?? result.cases.find(test => test.diagnostic)?.diagnostic
      setConsoleOpen(Boolean(mode === 'run' || diagnostic || result.stdout || result.stderr))
      if (mode === 'test') {
        tested.current = submitted
        setStale(sources.current !== submitted)
        setTestResult(result)
        if (result.cases.length === task.cases.length && result.cases.every(item => item.status === 'pass') && sources.current === submitted) setTab('Explanation')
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
      if (event.target instanceof Element && event.target.closest('textarea, input, select')) return
      event.preventDefault()
      void run(event.shiftKey ? 'test' : 'run')
    }
    window.addEventListener('keydown', shortcut)
    return () => window.removeEventListener('keydown', shortcut)
  })

  const jump = (line: number, file = filename) => {
    if (!editable.includes(file) && Object.hasOwn(provided, file)) {
      setAssetFile(file)
      setModal('assets')
      return
    }
    setMobilePane('editor')
    if (file !== filename && editable.includes(file)) openFile(file)
    setJumpTarget({ file, line })
  }

  function reset(restore = false) {
    const replacement = restore ? backup : starters[filename]
    if (replacement === undefined) return
    writeFile(replacement, true)
    clearResult()
    setEditorRevision(value => value + 1)
    setModal(null)
    setMobilePane('editor')
    window.requestAnimationFrame(() => editor.current?.focus())
  }

  async function revealSolution() {
    try {
      let content: Record<string, string>
      if (task.project) {
        const prefix = `../../authoring/solutions/${quest.id}-practice/`
        const modules = Object.entries(projectSolutions).filter(([path]) => path.startsWith(prefix))
        content = Object.fromEntries(await Promise.all(modules.map(async ([path, load]) => [path.slice(prefix.length), await load()] as const)))
      } else {
        const load = solutions[`../../authoring/solutions/${quest.id}-practice.py`]
        if (!load) return
        content = { [task.filename]: await load() }
      }
      update(item => ({ ...item, solutionSeen: true }))
      setSolutionFile(Object.keys(content)[0] ?? '')
      setSolution(content)
    } catch {
      setSolutionFile('error')
      setSolution({ error: 'The worked solution could not be loaded. Close this dialog and try again.' })
    }
  }

  async function download(source = sources.current, earlier = false) {
    const link = document.createElement('a')
    let blob: Blob
    if (task.project) {
      const { archiveProject } = await import('./projectArchive.mjs')
      const files = Object.fromEntries(Object.entries(source).filter(([file]) => file !== report?.filename))
      const archive = task.project.archive + (earlier ? '-earlier' : '')
      blob = new Blob([Uint8Array.from(archiveProject(archive, { ...assets, ...files }))], { type: 'application/zip' })
      link.download = `${archive}.zip`
    } else {
      blob = new Blob([source[filename]], { type: 'text/x-python' })
      link.download = earlier ? filename.replace(/\.py$/, '-earlier.py') : filename
    }
    const url = URL.createObjectURL(blob)
    link.href = url
    link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  const passed = Boolean(testResult && testResult.cases.length === task.cases.length && testResult.cases.every(item => item.status === 'pass'))
  const eligible = passed && !stale
  const completed = phase === 'practice' ? record.completedAt : record.independentAt
  const diagnostic = consoleResult?.diagnostic ?? consoleResult?.cases.find(test => test.diagnostic)?.diagnostic
  useEffect(() => {
    if (diagnosed.current === sources.current && diagnostic && (diagnostic.file ?? task.filename) === filename) editor.current?.mark(diagnostic.line)
  }, [diagnostic, filename, task.filename])
  const recentChecks = (record.attempts ?? []).filter(attempt => attempt.mode === 'test' && attempt.phase === phase).slice(-5).reverse()
  const runFailures = record.attempts?.filter(attempt => attempt.mode === 'test' && attempt.phase === 'practice' && attempt.passed < attempt.total).length ?? 0

  function explain() {
    if (tested.current !== sources.current || !eligible) return
    update(item => phase === 'practice'
      ? { ...item, completedAt: item.completedAt ?? Date.now(), assisted: item.completedAt ? item.assisted : Boolean(item.hints || item.solutionSeen) }
      : { ...item, independentAt: item.independentAt ?? Date.now() })
  }

  return <>
    <div className="mobile-tabs" role="group" aria-label="Quest panels">
      {(['brief', 'editor', 'feedback'] as const).map(pane => <button key={pane} aria-pressed={mobilePane === pane} onClick={() => setMobilePane(pane)}>{pane}</button>)}
    </div>
    {phase === 'transfer' && <div className="transfer-banner"><Shield size={17} /><span>{independentBuild
      ? 'Required independent build · Start from blank implementation files. Use the specification, documentation, and tests.'
      : 'Independent problem · Readings and notes available'}</span></div>}
    <div className={'workspace ' + (briefCollapsed ? 'brief-collapsed' : '')} data-mobile-pane={mobilePane}>
      <section className="panel brief-panel" aria-label="Quest brief">
        <div className="panel-heading">
          <BookOpen size={17} /><h2>Quest brief</h2>
          <button className="icon-button collapse-brief" aria-label="Collapse brief" onClick={() => setBriefCollapsed(true)}><PanelLeftClose size={16} /></button>
        </div>
        {phase === 'practice' && <p className="story">{quest.story}</p>}
        <div className="workspace-references"><button className="text-button" onClick={onReferences}><FileText size={15} /> Chapter readings and notes</button>
          {independentBuild && Object.hasOwn(provided, 'build-contract.md') && <button className="text-button" onClick={() => {
            setAssetFile('build-contract.md')
            setModal('assets')
          }}><FileText size={15} /> Build specification</button>}
          {providedFiles.length > 0 && <button className="text-button" onClick={() => setModal('assets')}><FileCode2 size={15} /> View provided files</button>}
          {task.project && <button className="text-button" onClick={() => void download()}><Download size={15} /> Download project ZIP</button>}
          {earlierFiles && <button className="text-button" onClick={() => void download(earlierFiles, true)}><Download size={15} /> Download earlier draft</button>}
          {mission && <a href="https://docs.python.org/3/tutorial/" target="_blank" rel="noreferrer">Python documentation</a>}
        </div>
        {report && <div className="local-project">
          <p>Download the ZIP and follow its README to run the project on your computer. When <code>{report.command}</code> finishes, import <code>{report.filename}</code> and run the browser checks.</p>
          <label htmlFor="project-run-report">Import local run report</label>
          <input id="project-run-report" type="file" accept=".json,application/json" disabled={Boolean(busy)}
            onChange={event => {
              const file = event.currentTarget.files?.[0]
              event.currentTarget.value = ''
              if (file) void importReport(file)
            }} />
          <p role="status">{reportError || (Object.hasOwn(sources.current, report.filename) ? 'Report imported. Run tests to review it.' : 'Waiting for a local run report.')}</p>
        </div>}
        <Brief task={task} mission={mission} />
      </section>

      <section className="panel code-panel" aria-label="Code workspace">
        <div className="panel-heading code-heading">
          {briefCollapsed && <button className="icon-button expand-brief" aria-label="Expand brief" onClick={() => setBriefCollapsed(false)}><PanelLeftOpen size={16} /></button>}
          <Code2 size={18} /><h2>Code workspace</h2><span className="language"><span /> Python 3</span>
        </div>
        <div className="file-bar">
          {task.project ? <div className="project-tabs" role="group" aria-label="Project files">
            {editable.map(file => <button key={file} className="file-tab" aria-pressed={filename === file} onClick={() => openFile(file)}>{file}</button>)}
          </div> : <div className="file-tab"><FileCode2 size={15} /><span>{filename}</span></div>}
          <div className="file-actions">
            {copied && <span className="copy-status" role="status">Copied</span>}
            <button className="icon-button" title="Copy code" aria-label="Copy code" onClick={async () => {
              try { await navigator.clipboard.writeText(sources.current[filename]); setCopied(true); window.setTimeout(() => setCopied(false), 1500) }
              catch { void download() }
            }}><Copy size={15} /></button>
            <button className="icon-button" title={task.project ? "Download project" : "Download code"} aria-label={task.project ? "Download project" : "Download code"} onClick={() => void download()}><Download size={15} /></button>
            <button className="icon-button" title="Reset code" aria-label="Reset code" disabled={Boolean(busy)} onClick={() => setModal('reset')}><RotateCcw size={15} /></button>
          </div>
        </div>
        <span id="editor-help" className="sr-only">Control or Command plus Enter runs the program. Add Shift to run the tests. Tab indents. Press Escape, then Tab, to move to the next control.</span>
        <Editor key={`${phase}-${filename}-${editorRevision}`} ref={editor} initialCode={sources.current[filename]} plainText={!filename.endsWith('.py')} label={task.project ? `${filename} editor` : undefined} onChange={onEditorChange} />
        <div className="editor-status"><span><Braces size={13} /> {filename.endsWith('.md') ? 'Markdown' : filename.endsWith('.json') ? 'JSON' : 'Python'}</span><span>Tab indents · Esc then Tab leaves</span></div>
        <div className="run-bar">
          <button className="button subtle" onClick={() => { setMobilePane('editor'); setConsoleOpen(!consoleOpen) }} aria-expanded={consoleOpen}><Terminal size={16} /> <span>Console</span>{consoleOpen ? <ChevronDown size={12} /> : <ChevronUp size={12} />}</button>
          <div className="run-actions"><button className="button subtle" onClick={() => void run('run')} disabled={Boolean(busy)} title="Run (Ctrl / Cmd + Enter)"><Play size={14} />{busy === 'run' ? 'Running…' : report ? 'Review report' : task.entry ? 'Run example' : 'Run'}</button>
          <button className="button primary" onClick={() => void run('test')} disabled={Boolean(busy)} title="Run tests (Ctrl / Cmd + Shift + Enter)"><FlaskConical size={15} />{busy === 'test' ? 'Testing…' : 'Run tests'}</button></div>
        </div>
        {consoleOpen && <div className="console" role="region" aria-label="Console output">
          <div className="console-head"><Terminal size={14} /> Output <button className="icon-button" onClick={() => setConsoleOpen(false)} aria-label="Close console"><X size={14} /></button></div>
          <div className="console-content" aria-live="polite">
            {consoleError && <p className="error">{consoleError}</p>}
            {diagnostic && <DiagnosticView diagnostic={diagnostic} jump={jump} />}
            {consoleResult?.stdout && <pre>{consoleResult.stdout}</pre>}
            {consoleResult?.stderr && <pre className="error">{consoleResult.stderr}</pre>}
            {consoleResult?.status !== undefined && <p className="console-exit">Exit status {consoleResult.status}</p>}
            {!consoleError && !diagnostic && !consoleResult?.stdout && !consoleResult?.stderr && consoleResult?.status === undefined && <p>{consoleResult ? 'Finished with no console output.' : 'Run your code to see its output here.'}</p>}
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
          {completed && <div className="completion"><Check size={18} /><strong>{phase === 'transfer' ? independentBuild ? 'Build completed · explanation self-reviewed' : 'Fresh problem completed' : record.assisted ? 'Completed with help' : mission ? 'Mission passed' : 'Practice passed'}</strong></div>}
          {!completed && (eligible ? <>
            <p className="feedback-note success"><Check size={15} /> All {task.cases.length} visible tests passed.</p>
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
          {completed && onNext && <div className="completion-actions"><button className="button primary" onClick={onNext}>Continue to {nextLabel}</button></div>}
        </div>}
        {tab === 'World' && (mission ? <WorldEffect quest={quest} record={record} restored={regionRestored} pending="Pass the chapter’s independent build to restore this region.">
          <button className="button subtle" onClick={onMap}><Map size={15} /> Open world map</button>
        </WorldEffect> : <div className="feedback-body"><p>Pass the chapter’s independent build to restore this region.</p><button className="button subtle" onClick={onMap}><Map size={15} /> Open world map</button></div>)}
      </section>
    </div>

    {modal === 'reset' && <Dialog title="Reset code" close={() => setModal(null)}>
      <div className="dialog-body"><p>{task.independentFiles?.includes(filename) ? 'Clear this file.' : 'Replace this file with the starter.'} Your current code will be kept as a backup.</p><div className="dialog-buttons">
      {backup !== undefined && <button className="button subtle" onClick={() => reset(true)}>Restore backup</button>}
      <button className="button primary" onClick={() => reset()}>{task.independentFiles?.includes(filename) ? 'Clear file' : 'Restore starter'}</button></div></div>
    </Dialog>}
    {modal === 'solution' && <Dialog title="Worked solution" wide={solution !== null} close={() => setModal(null)}>
      <div className="dialog-body">{solution === null ? <><p>Reviewing this solution records the practice as assisted.{quest.kind !== 'exercise' && ' A separate independent problem follows practice.'}</p>
      <button className="button primary" onClick={() => void revealSolution()}>Reveal solution</button></> : <>
        {Object.keys(solution).length > 1 && <div className="project-tabs dialog-tabs" role="group" aria-label="Solution files">
          {Object.keys(solution).map(file => <button key={file} className="file-tab" aria-pressed={solutionFile === file} onClick={() => setSolutionFile(file)}>{file}</button>)}
        </div>}
        <pre className="example asset-preview" tabIndex={0} aria-label={solutionFile}>{solution[solutionFile]}</pre>
      </>}</div>
    </Dialog>}
    {modal === 'assets' && providedFiles.length > 0 && <Dialog title="Provided files" wide close={() => setModal(null)}>
      <div className="dialog-body">
        <label className="asset-picker">Read-only project file
          <select value={assetFile} onChange={event => setAssetFile(event.target.value)}>
            {providedFiles.map(file => <option key={file}>{file}</option>)}
          </select>
        </label>
        <pre className="example asset-preview" tabIndex={0} aria-label={assetFile}>{provided[assetFile]}</pre>
      </div>
    </Dialog>}
  </>
}
