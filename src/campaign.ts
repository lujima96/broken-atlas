import type { Assessment, Chapter, Cycle, Quest } from './content'
import type { AssessmentAttempt, Progress } from './progress'

export type StepKind = 'reading' | 'quiz' | 'exercise' | 'practice' | 'transfer' | 'test' | 'mission' | 'mission-variant' | 'review'
export type GateState = 'locked' | 'available' | 'in_progress' | 'passed'

export interface Step {
  id: string
  kind: StepKind
  title: string
  quest?: Quest
  cycle?: Cycle
  state: GateState
  reason?: string
  optional?: boolean
}

export interface ChapterPath {
  chapter: Chapter
  steps: Step[]
  opened: boolean
  restored: boolean
  checkpoint: boolean
  reason?: string
}

export const stateLabels: Record<GateState, string> = {
  locked: 'Locked', available: 'Available', in_progress: 'In progress', passed: 'Passed',
}

export const stepLabels: Record<StepKind, string> = {
  reading: 'Reading', quiz: 'Reading quiz', exercise: 'Coding exercise', practice: 'Coding practice', transfer: 'Fresh coding problem',
  test: 'Chapter test', mission: 'Chapter coding mission', 'mission-variant': 'Independent mission variant', review: 'Optional review',
}

export const stepId = (kind: StepKind, id: string) => `${kind}:${id}`
export const chapterKey = (chapter: Chapter) => `${chapter.id}@${chapter.version}`
export const assessmentKey = (chapter: Chapter, step: Pick<Step, 'id'>) => `${chapterKey(chapter)}/${step.id}`

export function quizKey(chapter: Chapter, step: Pick<Step, 'id'>, quiz: Assessment) {
  const base = assessmentKey(chapter, step)
  return quiz.version && quiz.version > 1 ? `${base}/v${quiz.version}` : base
}

export function buildCampaign(chapters: Chapter[], quests: Quest[], progress: Progress, founderQuest: string): ChapterPath[] {
  const byId = new Map(quests.map(quest => [quest.id, quest]))
  const paths: ChapterPath[] = []
  for (const chapter of chapters) {
    const preceding = paths.find(path => path.chapter.id === chapter.prerequisite)
    const checkpoint = progress.track === 'founder' && chapter.cycles[0].quest === founderQuest
    const opened = !chapter.prerequisite || Boolean(preceding?.restored) || checkpoint ||
      Boolean(progress.retainedChapterAccess?.includes(chapter.id))
    const reason = opened ? undefined : `Pass the chapter test and coding mission in ${preceding?.chapter.title ?? 'the previous chapter'}.`
    const steps: Step[] = []

    function add(kind: StepKind, title: string, details: { quest?: Quest; cycle?: Cycle; optional?: boolean }, prerequisite?: Step) {
      const id = stepId(kind, kind === 'test' ? chapter.id : details.quest!.id)
      const key = assessmentKey(chapter, { id })
      const record = details.quest && progress.records[`${details.quest.id}@${details.quest.version}`]
      const quiz = kind === 'quiz' ? details.cycle : undefined
      const assessment = progress.assessments[quiz ? quizKey(chapter, { id }, quiz.quiz) : key]
      const earlierPass = quiz?.earlierQuiz && progress.assessments[quizKey(chapter, { id }, quiz.earlierQuiz)]?.passed
      const reading = progress.readings[key]
      const transfer = kind === 'transfer' || kind === 'mission-variant'
      const phase = transfer ? 'transfer' : 'practice'
      const passed = kind === 'quiz' || kind === 'test' ? assessment?.passed ?? earlierPass
        : kind === 'reading' ? reading?.finished
        : transfer ? record?.independentAt
        : record?.completedAt
      const started = kind === 'quiz' || kind === 'test'
        ? progress.activeTest?.key === key || assessment?.attempts.length || assessment?.draft
        : kind === 'reading' ? reading
        : record?.code?.[phase] !== undefined || record?.files?.[phase] || record?.attempts?.some(attempt => attempt.phase === phase)
      const blocked = reason ?? (prerequisite && prerequisite.state !== 'passed' ? `Complete ${prerequisite.title} first.` : undefined)
      const step: Step = { id, kind, title, ...details, state: blocked ? 'locked' : passed ? 'passed' : started ? 'in_progress' : 'available', reason: blocked }
      steps.push(step)
      return step
    }

    let required: Step | undefined
    for (const cycle of chapter.cycles) {
      const quest = byId.get(cycle.quest)!
      const reading = add('reading', cycle.reading.title, { quest, cycle }, required)
      const quiz = add('quiz', `${cycle.reading.title} quiz`, { quest, cycle }, reading)
      const legacyPass = Boolean(cycle.earlierQuiz && progress.assessments[quizKey(chapter, quiz, cycle.earlierQuiz)]?.passed)
      let previous = quiz
      for (const exerciseId of cycle.exercises ?? []) {
        const exercise = byId.get(exerciseId)!
        previous = add('exercise', exercise.title, { quest: exercise, cycle, optional: legacyPass }, legacyPass ? quiz : previous)
      }
      const practice = add('practice', quest.title, { quest, cycle }, legacyPass ? quiz : previous)
      required = add('transfer', `${quest.title} · Fresh problem`, { quest, cycle }, practice)
    }
    const test = add('test', 'Chapter test', {}, required)
    const missionQuest = byId.get(chapter.mission)!
    const mission = add('mission', missionQuest.title, { quest: missionQuest }, test)
    add('mission-variant', `${missionQuest.title} · Independent variant`, { quest: missionQuest }, mission)
    if (chapter.review) {
      const review = byId.get(chapter.review)!
      add('review', review.title, { quest: review }, required)
    }
    paths.push({ chapter, steps, opened, restored: mission.state === 'passed', checkpoint, reason })
  }
  return paths
}

export function retainChapterAccess(chapters: Chapter[], quests: Quest[], progress: Progress, founderQuest: string): Progress {
  if (progress.retainedChapterAccess !== undefined) return progress

  // Recreate the previous route once to preserve already-unlocked chapters after inserting new prerequisites.
  const previousChapters = chapters
    .filter(chapter => !['surveyors-trail', 'instrument-workshop'].includes(chapter.id))
    .map(chapter => chapter.id === 'relayworks' ? { ...chapter, prerequisite: 'signal-ridge' }
      : chapter.id === 'ledger-vault' ? { ...chapter, prerequisite: 'relayworks' } : chapter)
  const previousPaths = buildCampaign(previousChapters, quests, progress, founderQuest)
  const retainedChapterAccess = previousPaths
    .filter(({ chapter, opened }) => opened && ['relayworks', 'ledger-vault'].includes(chapter.id))
    .map(({ chapter }) => chapter.id)
  return { ...progress, retainedChapterAccess }
}

export function resolveStep(paths: ChapterPath[], active: string, founder: boolean) {
  const flat = paths.flatMap(path => path.steps)
  const exact = flat.find(step => step.id === active && step.state !== 'locked')
  if (exact) return exact

  // Earlier releases saved the quest ID directly. New gates are still required.
  const legacy = paths.find(path => path.steps.some(step => step.quest?.id === active))
  const fallback = founder ? paths.find(path => path.checkpoint) : paths[0]
  const path = legacy?.opened ? legacy : fallback ?? paths[0]
  return path.steps.find(step => step.state === 'available' || step.state === 'in_progress') ?? path.steps[0]
}

export function scoreAssessment(assessment: Assessment, variant: number, answers: Array<number | null>): number | null {
  const questions = assessment.variants[variant]
  if (!questions || answers.length !== questions.length ||
      answers.some((answer, index) => answer === null || !Number.isInteger(answer) || answer < 0 || answer >= questions[index].choices.length)) return null
  return questions.reduce((score, question, index) => score + Number(question.answer === answers[index]), 0)
}

export function recordAssessment(progress: Progress, key: string, attempt: AssessmentAttempt): Progress {
  const record = progress.assessments[key]
  return {
    ...progress,
    assessments: {
      ...progress.assessments,
      [key]: {
        attempts: [...(record?.attempts ?? []).slice(-19), attempt],
        passed: attempt.result === 'passed' ? attempt : record?.passed,
        nextVariant: attempt.variant + 1,
      },
    },
  }
}

export function abandonTest(progress: Progress): Progress {
  const active = progress.activeTest
  if (!active) return progress
  return recordAssessment({ ...progress, activeTest: undefined }, active.key, {
    variant: active.variant, at: Date.now(), answers: [], score: 0, result: 'abandoned',
  })
}
