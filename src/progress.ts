import { chapters, founderQuest, quests } from './content'
import { abandonTest, newerCopy, retainChapterAccess } from './campaign'
import type { RunMode } from './runner'
import { loadLocalProgress, saveLocalProgress } from './localProgress'
import type { LearningRecord } from './learning'

export type Track = 'founder' | 'beginner'
export type Phase = 'practice' | 'transfer'
export interface Attempt {
  at: number
  phase: Phase
  mode: RunMode
  passed: number
  total: number
  duration: number
  result: 'finished' | 'error'
}
export interface QuestRecord {
  code?: Partial<Record<Phase, string>>
  backup?: Partial<Record<Phase, string>>
  files?: Partial<Record<Phase, Record<string, string>>>
  fileBackups?: Partial<Record<Phase, Record<string, string>>>
  activeFile?: Partial<Record<Phase, string>>
  phase?: Phase
  hints?: number
  solutionSeen?: boolean
  prediction?: boolean
  reflection?: Partial<Record<Phase, string>>
  completedAt?: number
  assisted?: boolean
  independentAt?: number
  attempts?: Attempt[]
  delveRound?: number
  reviewedAt?: number
}
export interface Settings {
  contrast: boolean
  reducedMotion: boolean
  fontSize: number
  readingSize?: number
}
export interface AssessmentAttempt {
  variant: number
  at: number
  answers: Array<number | null>
  score: number
  result: 'passed' | 'failed' | 'abandoned'
}
export interface AssessmentDraft {
  variant: number
  answers: Array<number | null>
}
export interface AssessmentRecord {
  attempts: AssessmentAttempt[]
  passed?: AssessmentAttempt
  draft?: AssessmentDraft
  nextVariant?: number
}
export interface ReadingRecord {
  position: number
  finished?: boolean
}
export interface ActiveTest {
  key: string
  variant: number
}

export interface Progress {
  learning?: Record<string, LearningRecord>
  active: string
  track: Track
  settings: Settings
  records: Record<string, QuestRecord>
  assessments: Record<string, AssessmentRecord>
  readings: Record<string, ReadingRecord>
  notes: Record<string, string>
  activeTest?: ActiveTest
  retainedChapterAccess?: string[]
  independentBuildsEnabled?: true
  savedAt?: number
}

const storageKey = 'broken-atlas-recovery-v1'
const defaults: Progress = {
  active: founderQuest,
  track: 'founder',
  settings: { contrast: false, reducedMotion: false, fontSize: 14 },
  records: {},
  assessments: {},
  readings: {},
  notes: {},
}
let connection: Promise<IDBDatabase> | undefined

function database() {
  connection ??= new Promise<IDBDatabase>((resolve, reject) => {
    const request = indexedDB.open('broken-atlas', 1)
    request.onupgradeneeded = () => request.result.createObjectStore('progress')
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
    request.onblocked = () => reject(new Error('Local storage is blocked by another tab.'))
  })
  return connection
}

export function restoreProgress(value: Partial<Progress> | undefined): Progress {
  return retainChapterAccess(chapters, quests, abandonTest({ ...defaults, ...value, settings: { ...defaults.settings, ...value?.settings } }), founderQuest)
}

export async function loadProgress(): Promise<Progress> {
  const localFile = loadLocalProgress()
  let recovery: Partial<Progress> | undefined
  let stored: Partial<Progress> | undefined
  try {
    const text = localStorage.getItem(storageKey)
    if (text) recovery = JSON.parse(text)
  } catch {
    // IndexedDB can still be available when synchronous recovery is restricted.
  }
  try {
    const db = await database()
    stored = await new Promise((resolve, reject) => {
      const request = db.transaction('progress').objectStore('progress').get('local')
      request.onsuccess = () => resolve(request.result)
      request.onerror = () => reject(request.error)
    })
  } catch {
    // The recovery copy alone is still usable.
  }
  const local = await localFile
  const browser = newerCopy(stored, recovery)
  const selected = newerCopy(local.progress, browser)
  const restored = restoreProgress(selected)
  const changedOnLoad = restored.savedAt === undefined || Boolean(selected?.activeTest) || !selected?.independentBuildsEnabled
  const value = changedOnLoad
    ? { ...restored, savedAt: Math.max(Date.now(), (restored.savedAt ?? 0) + 1) }
    : restored
  // Migrate existing browser work to the file, or refill browser storage from it.
  saveRecovery(value)
  void saveBrowserProgress(value).catch(() => {})
  if (local.available) void saveLocalProgress(value).catch(() => {})
  return value
}

export function saveRecovery(progress: Progress) {
  try {
    const text = localStorage.getItem(storageKey)
    const previous = text && JSON.parse(text)
    if (previous && newerCopy(previous, progress) === previous) return true
  } catch {
    // A damaged or unavailable recovery copy must not prevent a new save.
  }
  try {
    localStorage.setItem(storageKey, JSON.stringify(progress))
    return true
  } catch {
    return false
  }
}

async function saveBrowserProgress(progress: Progress) {
  const db = await database()
  return new Promise<void>((resolve, reject) => {
    const transaction = db.transaction('progress', 'readwrite')
    const store = transaction.objectStore('progress')
    const previous = store.get('local')
    previous.onsuccess = () => {
      if (newerCopy(previous.result, progress) === progress) store.put(progress, 'local')
    }
    transaction.oncomplete = () => resolve()
    transaction.onerror = () => reject(transaction.error)
    transaction.onabort = () => reject(transaction.error)
  })
}

export async function saveProgress(progress: Progress, closing = false): Promise<'file' | 'browser'> {
  const recovery = saveRecovery(progress)
  const [browser, file] = await Promise.allSettled([
    saveBrowserProgress(progress), saveLocalProgress(progress, closing),
  ])
  if (file.status === 'fulfilled' && file.value) return 'file'
  if (browser.status === 'fulfilled' || recovery) return 'browser'
  throw new Error('Progress could not be saved.')
}
