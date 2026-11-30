import type { Task } from './content'

export interface Diagnostic {
  message: string
  clue: string
  line: number | null
  raw?: string
  file?: string
}

export interface CaseResult {
  status: 'pass' | 'fail' | 'error'
  actual?: string
  detail?: string
  diagnostic?: Diagnostic
}

export interface ExecutionResult {
  cases: CaseResult[]
  diagnostic?: Diagnostic
  stdout: string
  stderr?: string
  status?: number
  duration: number
}

export type RuntimeState = 'idle' | 'loading' | 'ready' | 'error'
export type RunMode = 'run' | 'test'

let worker: Worker | undefined
let warm: Promise<Worker> | undefined
let runtime: RuntimeState = 'idle'
let executing = false
const listeners = new Set<(state: RuntimeState) => void>()

function setRuntime(state: RuntimeState) {
  runtime = state
  listeners.forEach(listener => listener(state))
}

export function subscribeRuntime(listener: (state: RuntimeState) => void) {
  listeners.add(listener)
  listener(runtime)
  return () => { listeners.delete(listener) }
}

function reset(state: RuntimeState) {
  worker?.terminate()
  worker = undefined
  warm = undefined
  setRuntime(state)
}

export function warmPython(): Promise<Worker> {
  if (warm) return warm
  setRuntime('loading')
  const started = performance.now()
  warm = Promise.resolve().then(() => new Promise<Worker>((resolve, reject) => {
    const active = new Worker(`${import.meta.env.BASE_URL}runtime/runner.js`, { name: 'atlas-python' })
    worker = active
    const wait = window.setTimeout(() => fail('Python took too long to start. Try again.'), 35000)
    function fail(message: string) {
      window.clearTimeout(wait)
      reject(new Error(message))
    }
    active.onerror = () => fail('The Python worker could not start.')
    active.onmessage = ({ data }) => {
      if (data.type === 'fatal') {
        fail('Python could not load. Check your connection and try again.')
      } else if (data.type === 'ready') {
        window.clearTimeout(wait)
        active.onerror = null
        performance.measure('Atlas Python startup', { start: started })
        setRuntime('ready')
        resolve(active)
      }
    }
    active.postMessage({ type: 'warm' })
  })).catch(error => {
    reset('error')
    throw error
  })
  return warm
}

export async function executePython(task: Task, code: string, mode: RunMode, {
  input = task.cases[0]?.stdin ?? [], files, sample = false,
}: { input?: string[]; files?: Record<string, string>; sample?: boolean } = {}): Promise<ExecutionResult> {
  if (executing) throw new Error('A Python run is still in progress. Try again in a moment.')
  executing = true
  const started = performance.now()
  try {
    const active = await warmPython()
    return await new Promise((resolve, reject) => {
      const executionTimeout = () => window.setTimeout(() => fail('This run exceeded five seconds. Check whether your loop can finish, then try again.'), 5000)
      const packageTimeout = task.packages?.includes('scikit-learn') ? 60000
        : task.packages?.some(name => name === 'pandas' || name === 'numpy') ? 45000 : 20000
      let wait = task.packages?.length
        ? window.setTimeout(() => fail('An optional Python package took too long to load. Try again.'), packageTimeout)
        : executionTimeout()
      function fail(message: string) {
        window.clearTimeout(wait)
        reset('idle')
        reject(new Error(message))
      }
      active.onerror = () => fail('The Python worker stopped. Try another run.')
      active.onmessage = ({ data }) => {
        if (data.type === 'executing') {
          window.clearTimeout(wait)
          wait = executionTimeout()
        } else if (data.type === 'result') {
          window.clearTimeout(wait)
          active.onerror = null
          resolve(data.result)
        } else if (data.type === 'fatal') {
          fail('Python stopped while running this submission. Try another run.')
        }
      }
      active.postMessage({
        type: 'execute',
        payload: { mode, code, entry: task.entry, filename: task.filename, cases: task.cases, input, project: task.project, files, packages: task.packages, sample, numericTolerance: task.numericTolerance },
      })
    })
  } finally {
    executing = false
    performance.measure(`Atlas Python ${mode}`, { start: started })
  }
}
