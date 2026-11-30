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
    const files = task.project ? [task.filename, ...Object.keys(task.project.files),
      ...(task.project.runReport ? [task.project.runReport.filename] : [])] : []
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
        if (new Set(question.choices).size !== question.choices.length || question.choices.includes(question.feedback)) {
          throw new Error(`${chapter.id} ${label} has duplicate choices or an explanation inside the choices: ${question.prompt}`)
        }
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
  function checkChoicePositions(label, assessment) {
    for (const variant of assessment.variants) {
      const positions = new Map()
      for (const question of variant) {
        const position = question.choiceOrder?.indexOf(question.answer) ?? question.answer
        positions.set(position, (positions.get(position) ?? 0) + 1)
      }
      if ([...positions.values()].some(count => count >= assessment.minimum || count > variant.length * 2 / 3)) {
        throw new Error(`${chapter.id} ${label} concentrates too many correct answers in one displayed position.`)
      }
    }
  }

  const quizPrompts = new Set()
  for (const cycle of chapter.cycles) {
    const quest = needQuest(cycle.quest, 'quest')
    if (quest.kind !== 'quest' || cycle.reading.run.trim() !== quest.example.code.trim()) {
      throw new Error(`${cycle.quest} must show the same worked example beside its prediction prompt.`)
    }
    if (!cycle.reading.sections.some(section => section.example) || !cycle.exercises?.length) {
      throw new Error(`${cycle.quest} requires a runnable reading example and a scaffolded exercise before practice.`)
    }
    checkReferences('reading quiz', cycle.quiz, [cycle.quest], quizPrompts)
    checkChoicePositions('reading quiz', cycle.quiz)
    if (cycle.earlierQuiz) checkReferences('archived quiz', cycle.earlierQuiz, [cycle.quest])
    if (cycle.quiz.minimum !== 8 || cycle.quiz.variants.some(variant => variant.length !== 10)) {
      throw new Error(`${cycle.quest} requires ten questions in every quiz variant and an eight-answer passing standard.`)
    }
    for (const exercise of cycle.exercises ?? []) needQuest(exercise, 'exercise')
  }
  checkReferences('chapter test', chapter.test, chapter.cycles.map(cycle => cycle.quest), quizPrompts)
  if (chapter.earlierTest) {
    checkReferences('archived chapter test', chapter.earlierTest, chapter.cycles.map(cycle => cycle.quest))
    if ((chapter.test.version ?? 1) <= (chapter.earlierTest.version ?? 1))
      throw new Error(`${chapter.id} must version its chapter test above the archived test.`)
  }
  checkChoicePositions('chapter test', chapter.test)
  for (const variant of chapter.test.variants) {
    if (chapter.cycles.some(cycle => !variant.some(question => question.reference === cycle.quest))) {
      throw new Error(`${chapter.id} chapter test must sample every cycle in each variant.`)
    }
  }
  const mission = needQuest(chapter.mission, 'boss')
  if (!mission.task.reflectionPrompt) throw new Error(`${mission.id} must have a mission explanation rubric.`)
  if (mission.kind !== 'boss' || !mission.transfer.independentFiles?.length || !mission.transfer.reflectionPrompt ||
      (mission.transfer.project && !mission.transfer.project.assets?.['build-contract.md'])) {
    throw new Error(`${mission.id} needs an independent build with blank implementation files, a specification and reflection.`)
  }
  if (chapter.review) needQuest(chapter.review, 'delve')
}

if (assigned.size !== quests.size) throw new Error('Every quest must be assigned to a chapter step.')
console.log(`Validated ${chapters.length} chapters and ${curriculum.length} versioned quests.`)
