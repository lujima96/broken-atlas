import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react'
import {
  ArrowLeft, ArrowRight, BookOpen, Check, ChevronDown, ChevronRight, Circle, Code2, Compass, Flame,
  Gem, Map, MapPin, Menu, Mountain, Settings2, Shield, Sparkles,
} from 'lucide-react'
import { beginnerQuest, founderQuest, getQuest, quests, type Quest } from './content'
import { Delve, WorldEffect } from './Learning'
import { loadProgress, recordKey, saveProgress, saveRecovery, type Progress, type QuestRecord, type Track } from './progress'
import { Dialog } from './Dialog'

const QuestWorkspace = lazy(() => import('./QuestWorkspace').then(module => ({ default: module.QuestWorkspace })))

type View = 'quest' | 'map' | 'ledger'
type SaveState = 'saved' | 'saving' | 'unavailable'

const blankRecord: QuestRecord = {}

const lessonGroups = [
  { title: 'Core lessons', quests: quests.filter(quest => quest.kind === 'quest') },
  { title: 'Challenges', quests: quests.filter(quest => quest.kind !== 'quest') },
]

export function accessible(quest: Quest, progress: Progress) {
  if (progress.records[recordKey(quest)]?.completedAt) return true
  if (progress.track === 'founder' && quest.id === founderQuest) return true
  return quest.prerequisites.every(id => {
    const prerequisite = getQuest(id)
    return prerequisite && progress.records[recordKey(prerequisite)]?.completedAt
  })
}

function CompassMark() {
  return <span className="compass-mark" aria-hidden="true"><Compass size={23} strokeWidth={1.35} /></span>
}

export function App() {
  const [progress, setProgress] = useState<Progress | null>(null)
  const current = useRef<Progress | null>(null)
  const timer = useRef<number | undefined>(undefined)
  const [saved, setSaved] = useState<SaveState>('saved')
  const [view, setView] = useState<View>('quest')
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  useEffect(() => {
    let mounted = true
    void loadProgress().then(value => {
      if (!mounted) return
      const start = new URLSearchParams(window.location.search).get('start')
      if (start === 'beginner' && !Object.keys(value.records).length) value = { ...value, active: beginnerQuest, track: 'beginner' }
      current.current = value
      setProgress(value)
    })
    const flush = () => {
      if (!current.current) return
      saveRecovery(current.current)
      void saveProgress(current.current).catch(() => {})
    }
    const onVisibility = () => { if (document.visibilityState === 'hidden') flush() }
    window.addEventListener('pagehide', flush)
    document.addEventListener('visibilitychange', onVisibility)
    return () => {
      mounted = false
      window.clearTimeout(timer.current)
      window.removeEventListener('pagehide', flush)
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [])

  const update = useCallback((change: (value: Progress) => Progress, redraw = true) => {
    if (!current.current) return
    const next = change(current.current)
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

  function updateRecord(quest: Quest, change: (record: QuestRecord) => QuestRecord, redraw = true) {
    const key = recordKey(quest)
    update(value => ({ ...value, records: { ...value.records, [key]: change(value.records[key] ?? blankRecord) } }), redraw)
  }

  if (!progress) return <div className="loading-shell" role="status"><CompassMark /> Opening the Atlas…</div>

  const quest = getQuest(progress.active) ?? quests[0]
  const record = progress.records[recordKey(quest)] ?? blankRecord
  const { settings } = progress
  const finished = quests.filter(item => progress.records[recordKey(item)]?.completedAt)
  const independent = quests.filter(item => progress.records[recordKey(item)]?.independentAt)
  const selectedIndex = quests.findIndex(item => item.id === quest.id)
  const next = quests[selectedIndex + 1]
  const previous = quests[selectedIndex - 1]

  function openQuest(item: Quest) {
    if (!current.current || !accessible(item, current.current)) return
    update(value => ({ ...value, active: item.id }))
    setView('quest')
    setSidebarOpen(false)
  }

  function openTrack(track: Track) {
    update(value => ({ ...value, active: track === 'founder' ? founderQuest : beginnerQuest, track }))
    setView('quest')
    setSidebarOpen(false)
  }

  return <div className="app" data-contrast={settings.contrast} data-reduced-motion={settings.reducedMotion} style={{ '--editor-size': `${settings.fontSize}px` } as React.CSSProperties}>
    <a className="skip-link" href="#main">Skip to quest content</a>
    <header className="topbar">
      <div className="top-brand">
        <button className="icon-button mobile-menu" aria-expanded={sidebarOpen} aria-label="Toggle campaign navigation" onClick={() => setSidebarOpen(!sidebarOpen)}><Menu size={21} /></button>
        <button className="brand" onClick={() => setView('quest')} aria-label="The Broken Atlas, quest workspace"><CompassMark /><span>The Broken Atlas</span></button>
      </div>
      <nav className="top-nav" aria-label="Main">
        <button className={view === 'quest' ? 'current' : ''} aria-current={view === 'quest' ? 'page' : undefined} onClick={() => setView('quest')}><Code2 size={16} /><span>Quest workspace</span></button>
        <button className={view === 'map' ? 'current' : ''} aria-current={view === 'map' ? 'page' : undefined} onClick={() => setView('map')}><Map size={16} /><span>World map</span></button>
        <button className={view === 'ledger' ? 'current' : ''} aria-current={view === 'ledger' ? 'page' : undefined} onClick={() => setView('ledger')}><BookOpen size={16} /><span>Guild ledger</span></button>
      </nav>
      <div className="top-actions">
        <div className={'save-status ' + saved} aria-live="polite"><span />{saved === 'saved' ? 'Saved locally' : saved === 'saving' ? 'Saving…' : 'Save unavailable'}</div>
        <button className="icon-button settings-button" aria-label="Settings" title="Settings" onClick={() => setSettingsOpen(true)}><Settings2 size={19} /></button>
      </div>
    </header>

    <aside className={'campaign ' + (sidebarOpen ? 'sidebar-open' : '')} aria-label="Campaign">
      <div className="rail-top">
        <div className="micro rail-kicker">Campaign</div>
        <button className="region-nav" onClick={() => { setView('map'); setSidebarOpen(false) }}><span className="region-icon"><Mountain size={20} /></span><span><strong>The Ashen Reach</strong><small>Python Foundations</small></span><ChevronDown size={13} className="region-chevron" /></button>
      </div>
      <nav className="lesson-nav" aria-label="Region quests">
        {lessonGroups.map(group => <div className="lesson-group" key={group.title}>
          <p className="micro">{group.title}</p>
          {group.quests.map(item => {
            const done = progress.records[recordKey(item)]?.completedAt
            const active = item.id === quest.id && view === 'quest'
            const unlocked = accessible(item, progress)
            return <button key={item.id} className={['lesson-link', active ? 'active' : '', done ? 'done' : ''].join(' ')}
              onClick={() => openQuest(item)} disabled={!unlocked} aria-current={active ? 'page' : undefined}>
              <span className="lesson-number">{done ? <Check size={13} /> : item.kind === 'delve' ? <Gem size={13} /> : item.kind === 'boss' ? <Shield size={13} /> : item.number}</span>
              <span>{item.title}</span>{active && <ChevronRight className="active-chevron" size={15} />}
            </button>
          })}
        </div>)}
      </nav>
      <div className="rail-bottom">
        <div className="region-progress">
          <div><span>Region restored</span><strong>{finished.length} / {quests.length}</strong></div>
          <div className="region-progress-track" aria-hidden="true"><span style={{ width: `${finished.length / quests.length * 100}%` }} /></div>
        </div>
        <button className="beginner-link" onClick={() => openTrack(progress.track === 'founder' ? 'beginner' : 'founder')}>
          {progress.track === 'founder' ? <BookOpen size={14} /> : <Compass size={14} />}
          {progress.track === 'founder' ? 'Start at Python zero' : 'Resume Skyport Courier'}
        </button>
      </div>
    </aside>
    {sidebarOpen && <button className="sidebar-scrim" aria-label="Close campaign navigation" onClick={() => setSidebarOpen(false)} />}

    <main className="main" id="main">
      {view === 'quest' && <>
        <div className="breadcrumbs"><button onClick={() => setView('map')}><MapPin size={14} /> The Ashen Reach</button><ChevronRight size={13} /><span>{quest.kind === 'delve' ? 'Delve' : quest.kind === 'boss' ? 'Region boss' : `Lesson ${quest.number}`}</span></div>
        <section className={'hero ' + (record.completedAt ? 'hero-restored' : '')} aria-labelledby="quest-title">
          <div className="hero-content">
            <div className="hero-kicker micro"><span className="gold-diamond" /> {quest.kind === 'quest' ? 'Python Foundations' : quest.kind === 'delve' ? 'Replayable delve' : 'Integrated challenge'}</div>
            <h1 id="quest-title">{quest.title}</h1>
            <p>{quest.competency}<span className="hero-divider" />{quest.effort} min</p>
          </div>
          <div className="hero-label"><MapPin size={13} />{quest.location}{record.completedAt ? ' · Restored' : ''}</div>
        </section>
        {quest.kind === 'delve' ? <div className="delve-layout">
          <Delve key={recordKey(quest)} quest={quest} record={record} onFinish={round => updateRecord(quest, item => ({
            ...item,
            completedAt: item.completedAt ?? Date.now(),
            delveRound: round,
            reviewedAt: item.reviewedAt ?? (item.completedAt && Date.now() - item.completedAt >= 86_400_000 ? Date.now() : undefined),
          }))} />
          <div className="panel"><div className="panel-heading"><BookOpen size={16} /><h2>Quest brief</h2></div><div className="feedback-body"><p>{quest.story}</p></div><WorldEffect quest={quest} record={record} /></div>
        </div> : <Suspense fallback={<div className="workspace-loading" role="status">Opening code workspace…</div>}><QuestWorkspace key={recordKey(quest)} quest={quest} record={record}
          update={(change, redraw) => updateRecord(quest, change, redraw)} onMap={() => setView('map')} /></Suspense> }

        <footer className="quest-footer">
          {previous && accessible(previous, progress) ? <button className="text-button footer-prev" onClick={() => openQuest(previous)}><ArrowLeft size={15} />{previous.title}</button> : <span />}
          {next && <button className="text-button footer-next" onClick={() => openQuest(next)} disabled={!accessible(next, progress)}>{next.title}<ArrowRight size={15} /></button>}
        </footer>
      </>}
      {view === 'map' && <>
        <div className="breadcrumbs"><Map size={14} /><span>World map</span></div>
        <section className="hero"><div className="hero-content"><div className="hero-kicker micro"><span className="gold-diamond" /> Campaign region</div><h1>The Ashen Reach</h1><p>{finished.length} of {quests.length} locations restored</p></div></section>
        <section className="panel atlas-panel" aria-label="Locations in the Ashen Reach">
          <div className="panel-heading"><Map size={17} /><h2>Region routes</h2></div>
          <div className="map-route">
            {quests.map((item, index) => {
              const done = finished.includes(item)
              const unlocked = accessible(item, progress)
              return <button className={'map-location ' + (done ? 'map-done' : '')} disabled={!unlocked} key={item.id} onClick={() => openQuest(item)}>
                <span className="map-marker">{done ? <Flame size={18} /> : <Circle size={14} />}</span><small>{item.location}</small><strong>{item.title}</strong><span>{done ? 'Restored' : unlocked ? 'Available' : 'Locked'}</span>{index < quests.length - 1 && <i aria-hidden="true" />}
              </button>
            })}
          </div>
        </section>
      </>}
      {view === 'ledger' && <>
        <div className="breadcrumbs"><BookOpen size={14} /><span>Guild ledger</span></div>
        <section className="hero"><div className="hero-content"><div className="hero-kicker micro"><span className="gold-diamond" /> Competencies</div><h1>Guild Ledger</h1><p>{independent.length} independent {independent.length === 1 ? 'demonstration' : 'demonstrations'}</p></div></section>
        <section className="panel ledger-panel">
          <div className="panel-heading"><Sparkles size={17} /><h2>Logic</h2></div>
          {quests.map(item => {
            const state = progress.records[recordKey(item)]
            return <div className="ledger-row" key={item.id}><div><strong>{item.competency}</strong><small>{item.title}</small></div>
              <span>{state?.independentAt ? 'Demonstrated independently' : state?.reviewedAt ? 'Delayed review complete' : state?.assisted ? 'Completed with help' : state?.completedAt ? 'Practice complete' : 'In training'}</span>
            </div>
          })}
          <div className="ledger-remaining"><span>Systems · Later in the campaign</span><span>Models · Later in the campaign</span></div>
        </section>
      </>}
    </main>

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
