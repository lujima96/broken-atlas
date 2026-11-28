import { readFile } from 'node:fs/promises'
import { chapterSchema, curriculumSchema } from '../src/content/schema.mjs'

const readContent = async file => JSON.parse(await readFile(new URL(`../src/content/${file}`, import.meta.url), 'utf8'))
const curriculum = curriculumSchema.parse(await readContent('ashen-reach.json'))
const chapters = chapterSchema.parse(await readContent('chapters.json'))
const quests = new Map()

for (const quest of curriculum) {
  if (quests.has(quest.id)) throw new Error(`Duplicate quest: ${quest.id}`)
  quests.set(quest.id, quest)
  if (quest.kind === 'delve') continue
  for (const [phase, task] of (quest.kind === 'exercise' ? [['practice', quest.task]] : [['practice', quest.task], ['transfer', quest.transfer]])) {
    if (new Set(task.cases.map(test => test.name)).size !== task.cases.length) {
      throw new Error(`${quest.id} ${phase} has duplicate case names.`)
    }
    const files = task.project ? [task.filename, ...Object.keys(task.project.files)] : []
    for (const path of (task.project ? files.map(file => `${quest.id}-${phase}/${file}`) : [`${quest.id}-${phase}.py`])) {
      await readFile(new URL(`../authoring/solutions/${path}`, import.meta.url))
    }
  }
}

const assigned = new Set()
const chapterIds = new Set()
for (const chapter of chapters) {
  if (chapterIds.has(chapter.id) || (chapter.prerequisite && !chapterIds.has(chapter.prerequisite))) {
    throw new Error(`${chapter.id} has a duplicate ID or an out-of-order prerequisite.`)
  }
  chapterIds.add(chapter.id)
  const readingSections = new Map(chapter.cycles.map(cycle => [cycle.quest,
    new Set(cycle.reading.sections.map(section => section.title))]))

  function needQuest(id, kind) {
    const quest = quests.get(id)
    if (quest?.kind !== kind || quest.chapter_id !== chapter.id || assigned.has(id)) {
      throw new Error(`${chapter.id} has an invalid ${kind} reference: ${id}`)
    }
    assigned.add(id)
    return quest
  }
  function checkReferences(label, assessment, allowedReferences, prompts = new Set()) {
    for (const variant of assessment.variants) {
      for (const question of variant) {
        if (!allowedReferences.includes(question.reference) || prompts.has(question.prompt)) {
          throw new Error(`${chapter.id} ${label} has a repeated question or an invalid reading reference: ${question.prompt}`)
        }
        if (!readingSections.get(question.reference)?.has(question.topic)) {
          throw new Error(`${chapter.id} ${label} points to a missing reading section: ${question.topic}`)
        }
        prompts.add(question.prompt)
      }
    }
    return prompts
  }

  const quizPrompts = new Set()
  for (const cycle of chapter.cycles) {
    const quest = needQuest(cycle.quest, 'quest')
    if (quest.kind !== 'quest' || cycle.reading.run.trim() !== quest.example.code.trim()) {
      throw new Error(`${cycle.quest} must show the same worked example beside its prediction prompt.`)
    }
    checkReferences('reading quiz', cycle.quiz, [cycle.quest], quizPrompts)
    if (cycle.earlierQuiz) checkReferences('archived quiz', cycle.earlierQuiz, [cycle.quest])
    if (cycle.quiz.minimum !== 8 || cycle.quiz.variants.some(variant => variant.length !== 10)) {
      throw new Error(`${cycle.quest} requires ten questions in every quiz variant and an eight-answer passing standard.`)
    }
    for (const exercise of cycle.exercises ?? []) needQuest(exercise, 'exercise')
  }
  checkReferences('chapter test', chapter.test, chapter.cycles.map(cycle => cycle.quest), quizPrompts)
  const mission = needQuest(chapter.mission, 'boss')
  if (!mission.task.reflectionPrompt) throw new Error(`${mission.id} must have a mission explanation rubric.`)
  if (chapter.review) needQuest(chapter.review, 'delve')
}

if (assigned.size !== quests.size) throw new Error('Every quest must be assigned to a chapter step.')
console.log(`Validated ${chapters.length} chapters and ${curriculum.length} versioned quests.`)
