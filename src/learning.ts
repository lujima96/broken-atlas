import type { Chapter, LearningContent, Quest } from './content'
import type { Progress } from './progress'

export interface LearningRecord {
  code?: string
  answers?: Array<number | null>
  startedAt?: number
  walkthrough?: string[]
  helpUsed?: boolean
  solutionSeen?: boolean
  checks?: { code: string; passed: number; total: number; at: number }
  attempts?: Array<{ at: number; score: number; total: number }>
  nextDueAt?: number
  streak?: number
  evidence?: { code: string; at: number; startedAt: number; walkthrough: string[]; helpUsed: boolean; passed: number; total: number }
}

const day = 86_400_000
export function checksCurrent(record: LearningRecord, total: number) {
  return Boolean(record.checks && record.checks.code === record.code && record.checks.total === total && record.checks.passed === total)
}

export function finishDemonstration(record: LearningRecord, total: number, now = Date.now()): LearningRecord {
  if (!checksCurrent(record, total) || !record.startedAt || record.startedAt > now ||
      record.walkthrough?.length !== 3 || record.walkthrough.some(text => !text.trim()) || typeof record.helpUsed !== 'boolean') {
    throw new Error('Pass the current change checks, complete the walkthrough, and disclose help first.')
  }
  return { ...record, evidence: { code: record.code!, at: now, startedAt: record.startedAt,
    walkthrough: [...record.walkthrough], helpUsed: record.helpUsed, passed: total, total } }
}

export function finishReview(record: LearningRecord, review: LearningContent['reviews'][number], now = Date.now()): LearningRecord {
  const lastAttempt = record.attempts?.at(-1)
  if (!checksCurrent(record, review.task.cases.length) || record.answers?.length !== review.questions.length ||
      (lastAttempt && record.checks!.at <= lastAttempt.at) ||
      record.answers.some((answer, i) => answer === null || !Number.isInteger(answer) || !review.questions[i].choices[answer])) {
    throw new Error('Run the current coding checks and answer every review question first.')
  }
  const score = record.answers.filter((answer, i) => answer === review.questions[i].answer).length + 1
  const total = review.questions.length + 1
  const early = Boolean(record.nextDueAt && now < record.nextDueAt)
  const streak = score === total && !record.solutionSeen ? (record.streak ?? 0) + (early ? 0 : 1) : 0
  const interval = streak ? [3, 7, 14, 30][Math.min(streak - 1, 3)] : 1
  return { ...record, attempts: [...(record.attempts ?? []), { at: now, score, total }].slice(-50),
    streak, nextDueAt: early ? Math.min(record.nextDueAt!, now + interval * day) : now + interval * day }
}

export function reviewAvailability(review: LearningContent['reviews'][number], chapters: Chapter[], quests: Quest[], progress: Progress, now = Date.now()) {
  const chapterDone = (id: string) => {
    const chapter = chapters.find(chapter => chapter.id === id)
    const mission = quests.find(quest => quest.id === chapter?.mission)
    return mission ? progress.records[`${mission.id}@${mission.version}/independent-build@1`]?.independentAt : undefined
  }
  const times = review.sources.map(chapterDone)
  if (times.some(time => time === undefined)) return { available: false, due: false, dueAt: undefined }
  const record = progress.learning?.[`review:${review.id}`]
  const dueAt = record?.nextDueAt ?? Math.max(...times as number[]) + 3 * day
  const sourceIndex = Math.max(...review.sources.map(id => chapters.findIndex(chapter => chapter.id === id)))
  const laterChapter = chapters.some((chapter, index) => index >= sourceIndex + 2 && chapterDone(chapter.id) !== undefined)
  return { available: true, due: now >= dueAt || (!record?.attempts?.length && laterChapter), dueAt }
}
