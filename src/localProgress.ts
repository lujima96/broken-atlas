import { progressBackup, readProgressBackup } from './campaign'
import type { Progress } from './progress'

export const localProgressEnabled = import.meta.env.DEV
const endpoint = '/__atlas/progress'

export async function loadLocalProgress(): Promise<{ available: boolean; progress?: Progress }> {
  if (!localProgressEnabled) return { available: false }
  try {
    const response = await fetch(endpoint, { cache: 'no-store', signal: AbortSignal.timeout(3000) })
    if (response.status === 404) return { available: true }
    if (!response.ok) return { available: false }
    return { available: true, progress: readProgressBackup(await response.text()).progress }
  } catch {
    return { available: false }
  }
}

export async function saveLocalProgress(progress: Progress, closing = false): Promise<boolean> {
  if (!localProgressEnabled) return false
  const body = progressBackup(progress)
  if (closing && navigator.sendBeacon?.(endpoint, new Blob([body], { type: 'application/json' }))) return true
  const response = await fetch(endpoint, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body,
    keepalive: closing, signal: AbortSignal.timeout(5000),
  })
  if (!response.ok) throw new Error('Local file backup is unavailable.')
  return true
}
