import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { test } from 'node:test'
import ts from 'typescript'

const read = async file => readFile(new URL(file, import.meta.url), 'utf8')
const { outputText } = ts.transpileModule(await read('../src/campaign.ts'), {
  compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ESNext },
})
const { abandonTest, assessmentKey, buildCampaign, recordAssessment, resolveStep, scoreAssessment } =
  await import('data:text/javascript;base64,' + Buffer.from(outputText).toString('base64'))
const chapters = JSON.parse(await read('../src/content/chapters.json'))
const quests = JSON.parse(await read('../src/content/ashen-reach.json'))
const founder = 'skyport-courier'
const chapter = chapters[1]
const quizId = `quiz:${founder}`
const testId = `test:${chapter.id}`
const quizKey = assessmentKey(chapter, { id: quizId })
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
  const withQuiz = recordAssessment(value, quizKey, pass)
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
  assert.equal(scoreAssessment(quiz, 0, quiz.variants[0].map(item => item.answer)), 3)
  assert.equal(scoreAssessment(quiz, 1, quiz.variants[1].map(item => item.answer)), 3)
  const after = recordAssessment(recordAssessment(empty(), quizKey, pass), quizKey, { ...fail, variant: 1 })
  assert.equal(after.assessments[quizKey].passed, pass)
  assert.equal(after.assessments[quizKey].attempts.length, 2)
})
