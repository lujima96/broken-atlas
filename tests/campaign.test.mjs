import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { test } from 'node:test'
import ts from 'typescript'

const read = async file => readFile(new URL(file, import.meta.url), 'utf8')
const { outputText } = ts.transpileModule(await read('../src/campaign.ts'), {
  compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ESNext },
})
const { abandonTest, assessmentKey, buildCampaign, recordAssessment, resolveStep, scoreAssessment, quizKey: versionedQuizKey } =
  await import('data:text/javascript;base64,' + Buffer.from(outputText).toString('base64'))
const chapters = JSON.parse(await read('../src/content/chapters.json'))
const quests = JSON.parse(await read('../src/content/ashen-reach.json'))
const founder = 'skyport-courier'
const chapter = chapters[1]
const quizId = `quiz:${founder}`
const testId = `test:${chapter.id}`
const quizKey = versionedQuizKey(chapter, { id: quizId }, chapter.cycles[0].quiz)
const earlierQuizKey = assessmentKey(chapter, { id: quizId })
const testKey = assessmentKey(chapter, { id: testId })
const empty = () => ({ track: 'founder', records: {}, assessments: {}, readings: {}, notes: {} })
const campaign = value => buildCampaign(chapters, quests, value, founder)
const step = (value, id) => campaign(value).flatMap(path => path.steps).find(item => item.id === id)
const pass = { variant: 0, at: 1, answers: [], score: 3, result: 'passed' }
const fail = { variant: 0, at: 1, answers: [], score: 0, result: 'failed' }

function markReading(value) {
  value.readings[assessmentKey(chapter, { id: `reading:${founder}` })] = { position: 0, finished: true }
  return value
}

test('the founder starts at Skyport without marking the beginner chapter passed', () => {
  const paths = campaign(empty())
  assert.equal(resolveStep(paths, founder, true).id, `reading:${founder}`)
  assert.equal(paths[0].restored, false)
  assert.equal(paths[1].opened, true)
  assert.equal(paths[2].opened, false)
  assert.equal(step({ ...empty(), track: 'beginner' }, `reading:${founder}`).state, 'locked')
})

test('legacy drafts and coding passes survive while new quizzes remain required', () => {
  const value = markReading(empty())
  value.records[`${founder}@1`] = { code: { practice: 'print("saved")' }, completedAt: 1, independentAt: 2 }
  assert.equal(step(value, `practice:${founder}`).state, 'locked')
  const withQuiz = recordAssessment(value, earlierQuizKey, pass)
  assert.notEqual(quizKey, earlierQuizKey)
  assert.equal(withQuiz.assessments[quizKey], undefined)
  assert.equal(step(withQuiz, 'exercise:cargo-inspection').optional, true)
  assert.equal(withQuiz.records[`${founder}@1`].code.practice, 'print("saved")')
  assert.equal(step(withQuiz, `practice:${founder}`).state, 'passed')
  assert.equal(step(withQuiz, testId).state, 'available')
})

test('failed gates keep later work locked, and both chapter passes unlock the next chapter', () => {
  let value = markReading(empty())
  assert.equal(step(value, quizId).state, 'available')
  value = recordAssessment(value, quizKey, fail)
  assert.equal(step(value, `practice:${founder}`).state, 'locked')
  value = recordAssessment(value, quizKey, { ...pass, variant: 1 })
  assert.equal(step(value, 'exercise:cargo-inspection').state, 'available')
  assert.equal(step(value, `practice:${founder}`).state, 'locked')
  value.records['cargo-inspection@1'] = { completedAt: 1 }
  assert.equal(step(value, `practice:${founder}`).state, 'available')
  value.records[`${founder}@1`] = { attempts: [{ phase: 'practice', passed: 1, total: 4 }] }
  assert.equal(step(value, testId).state, 'locked')
  value.records[`${founder}@1`] = { completedAt: 1 }
  assert.equal(step(value, `transfer:${founder}`).state, 'available')
  assert.equal(step(value, testId).state, 'locked')
  value.records[`${founder}@1`].independentAt = 2
  assert.equal(step(value, testId).state, 'available')
  value = recordAssessment(value, testKey, fail)
  assert.equal(step(value, 'mission:courier-dispatch').state, 'locked')
  value.records['courier-dispatch@1'] = { completedAt: 3 }
  assert.equal(step(value, 'reading:signal-functions').state, 'locked')
  delete value.records['courier-dispatch@1']
  value = recordAssessment(value, testKey, { ...pass, variant: 1 })
  assert.equal(step(value, 'mission:courier-dispatch').state, 'available')
  assert.equal(step(value, 'reading:signal-functions').state, 'locked')
  value.records['courier-dispatch@1'] = { completedAt: 3 }
  assert.equal(step(value, 'reading:signal-functions').state, 'available')
  assert.equal(campaign(value)[1].restored, true)
})

test('abandoning clears the active attempt and advances to an equivalent variant', () => {
  const before = { ...empty(), activeTest: { key: testKey, variant: 0 } }
  const after = abandonTest(before)
  assert.equal(after.activeTest, undefined)
  assert.equal(after.assessments[testKey].attempts[0].result, 'abandoned')
  assert.equal(after.assessments[testKey].passed, undefined)
  assert.equal(after.assessments[testKey].nextVariant % chapter.test.variants.length, 1)
})

test('scores require a complete valid submission and passing evidence survives a later failure', () => {
  const quiz = chapter.cycles[0].quiz
  assert.equal(scoreAssessment(quiz, 0, [1, 2, null]), null)
  assert.equal(scoreAssessment(quiz, 0, [1, 2, 9]), null)
  assert.equal(scoreAssessment(quiz, 0, quiz.variants[0].map(item => item.answer)), 10)
  assert.equal(scoreAssessment(quiz, 1, quiz.variants[1].map(item => item.answer)), 10)
  const after = recordAssessment(recordAssessment(empty(), quizKey, pass), quizKey, { ...fail, variant: 1 })
  assert.equal(after.assessments[quizKey].passed, pass)
  assert.equal(after.assessments[quizKey].attempts.length, 2)
})

test('the Python-zero reading opens two script exercises in order', () => {
  const value = { ...empty(), track: 'beginner' }
  const id = 'ember-ledger'
  const chapter = chapters[0]
  const reading = assessmentKey(chapter, { id: `reading:${id}` })
  const quiz = versionedQuizKey(chapter, { id: `quiz:${id}` }, chapter.cycles[0].quiz)
  value.readings[reading] = { position: 0, finished: true }
  const after = recordAssessment(value, quiz, pass)
  assert.equal(step(after, 'exercise:first-signal').state, 'available')
  assert.equal(step(after, 'exercise:read-the-register').state, 'locked')
  after.records['first-signal@1'] = { completedAt: 1 }
  assert.equal(step(after, 'exercise:read-the-register').state, 'available')
  assert.equal(step(after, 'practice:ember-ledger').state, 'locked')
  after.records['read-the-register@1'] = { completedAt: 2 }
  assert.equal(step(after, 'practice:ember-ledger').state, 'available')
})

test('The Relayworks opens after the Signal Ridge mission without relocking the earlier route', () => {
  let value = markReading(empty())
  for (const chapter of chapters.slice(1, 3)) {
    for (const cycle of chapter.cycles) {
      const reading = assessmentKey(chapter, { id: `reading:${cycle.quest}` })
      const quiz = versionedQuizKey(chapter, { id: `quiz:${cycle.quest}` }, cycle.quiz)
      value.readings[reading] = { position: 0, finished: true }
      value = recordAssessment(value, quiz, pass)
      for (const exercise of cycle.exercises ?? []) value.records[`${exercise}@1`] = { completedAt: 1 }
      value.records[`${cycle.quest}@1`] = { completedAt: 1, independentAt: 2 }
    }
    value = recordAssessment(value, assessmentKey(chapter, { id: `test:${chapter.id}` }), pass)
    if (chapter.id !== 'signal-ridge') value.records[`${chapter.mission}@1`] = { completedAt: 3 }
  }
  assert.equal(step(value, 'reading:parse-relay-row').state, 'locked')
  value.records['relay-at-dawn@1'] = { completedAt: 3 }
  assert.equal(step(value, 'reading:parse-relay-row').state, 'available')
  assert.equal(step(value, 'mission:relay-report-cli').state, 'locked')
  assert.equal(step(value, 'practice:skyport-courier').state, 'passed')
})
