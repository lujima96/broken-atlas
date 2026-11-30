import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { test } from 'node:test'
import ts from 'typescript'

const read = async file => readFile(new URL(file, import.meta.url), 'utf8')
const { outputText } = ts.transpileModule(await read('../src/campaign.ts'), {
  compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ESNext },
})
const { abandonTest, assessmentKey, buildCampaign, independentBuildKey, newerCopy, progressBackup, readProgressBackup, recordAssessment, resolveStep, retainChapterAccess, scoreAssessment, quizKey: versionedQuizKey } =
  await import('data:text/javascript;base64,' + Buffer.from(outputText.replace("from './progressBackup.mjs'", `from ${JSON.stringify(new URL('../src/progressBackup.mjs', import.meta.url).href)}`)).toString('base64'))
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

test('backup import rejects malformed nested state before replacing learner work', () => {
  const valid = { ...empty(), active: founder, records: { 'saved@1': { code: { practice: 'print(1)' }, attempts: [] } } }
  for (const invalid of [
    { ...valid, records: { 'saved@1': null } },
    { ...valid, notes: { interview: {} } },
    { ...valid, assessments: { test: { attempts: null } } },
    { ...valid, assessments: { test: { attempts: [{ ...pass, answers: ['bad'] }] } } },
    { ...valid, records: { x: { files: { practice: { 'main.py': 12 } } } } },
    { ...valid, records: { x: { files: { practice: { '../outside.py': 'code' } } } } },
    { ...valid, settings: { fontSize: 'large' } },
    { ...valid, readings: { x: { position: -1 } } },
  ]) assert.throws(() => readProgressBackup(progressBackup(invalid)), /not a Broken Atlas/)
  assert.deepEqual(readProgressBackup(progressBackup(valid)).progress.records, valid.records)
})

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

test('the chapter test, mission, and independent build must all pass', () => {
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
  value.records['courier-dispatch@1'] = { completedAt: 3, independentAt: 3 }
  assert.equal(step(value, 'mission-variant:courier-dispatch').state, 'available')
  assert.equal(step(value, 'reading:signal-functions').state, 'locked')
  assert.equal(campaign(value)[1].restored, false)
  const mission = quests.find(item => item.id === 'courier-dispatch')
  value.records[independentBuildKey(mission)] = { code: { transfer: 'partial draft' } }
  assert.equal(step(value, 'mission-variant:courier-dispatch').state, 'in_progress')
  assert.equal(step(value, 'reading:signal-functions').state, 'locked')
  value.records[independentBuildKey(mission)].independentAt = 4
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
  assert.equal(scoreAssessment(quiz, 0, quiz.variants[0].map(item => item.answer)), 6)
  assert.equal(scoreAssessment(quiz, 1, quiz.variants[1].map(item => item.answer)), 6)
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

function passChapterTest(value, chapterId) {
  const chapter = chapters.find(item => item.id === chapterId)
  for (const cycle of chapter.cycles) {
    const reading = assessmentKey(chapter, { id: `reading:${cycle.quest}` })
    const quiz = versionedQuizKey(chapter, { id: `quiz:${cycle.quest}` }, cycle.quiz)
    value.readings[reading] = { position: 0, finished: true }
    value = recordAssessment(value, quiz, pass)
    for (const exercise of cycle.exercises ?? []) value.records[`${exercise}@1`] = { completedAt: 1 }
    value.records[`${cycle.quest}@1`] = { completedAt: 1, independentAt: 2 }
  }
  return recordAssessment(value, assessmentKey(chapter, { id: `test:${chapter.id}` }), pass)
}

function surveyedProgress() {
  let value = passChapterTest(empty(), 'ashen-reach')
  value.records['courier-dispatch@1'] = { completedAt: 3 }
  value = passChapterTest(value, 'signal-ridge')
  value.records['relay-at-dawn@1'] = { completedAt: 3 }
  return value
}

test('all chapters require independent builds for a new learner', () => {
  let value = retainChapterAccess(chapters, quests, { ...empty(), track: 'beginner' }, founder)
  assert.deepEqual(value.retainedChapterAccess, [])
  for (const [index, chapter] of chapters.entries()) {
    const mission = quests.find(quest => quest.id === chapter.mission)
    // Branch chapters share a prerequisite, so check every chapter this one unlocks.
    const nextReadings = chapters.filter(next => next.prerequisite === chapter.id).map(next => 'reading:' + next.cycles[0].quest)
    const nextStates = () => nextReadings.map(id => step(value, id).state)
    assert.equal(step(value, 'reading:' + chapter.cycles[0].quest).state, 'available')
    assert.equal(step(value, 'mission-variant:' + mission.id).state, 'locked')
    value = passChapterTest(value, chapter.id)
    assert.equal(step(value, 'mission:' + mission.id).state, 'available')
    assert.ok(nextStates().every(state => state === 'locked'))
    value.records[mission.id + '@' + mission.version] = { completedAt: 3 }
    assert.equal(step(value, 'mission-variant:' + mission.id).state, 'available')
    assert.ok(nextStates().every(state => state === 'locked'))
    value.records[independentBuildKey(mission)] = { independentAt: 4 }
    assert.equal(campaign(value)[index].restored, true)
    assert.ok(nextStates().every(state => state === 'available'))
  }
})

test('every previous ten-question pass still opens its original coding work and preserves feedback', () => {
  let value = {...empty(),track:'beginner',independentBuildsEnabled:true}
  for (const chapter of chapters) {
    value = passChapterTest(value, chapter.id)
    for (const cycle of chapter.cycles) {
      const currentKey = versionedQuizKey(chapter,{id:`quiz:${cycle.quest}`},cycle.quiz)
      delete value.assessments[currentKey]
      const old = cycle.quizHistory.at(-1)
      assert.equal(old.variants[0].length,10)
      const oldKey = versionedQuizKey(chapter,{id:`quiz:${cycle.quest}`},old)
      value.assessments[oldKey] = {attempts:[{...pass,answers:old.variants[0].map(q=>q.answer),score:10}],passed:pass}
      assert.equal(step(value,`quiz:${cycle.quest}`).state,'passed')
      assert.equal(step(value,`practice:${cycle.quest}`).state,'passed')
      assert.equal(value.assessments[currentKey],undefined)
      assert.equal(value.assessments[oldKey].attempts[0].answers.length,10)
    }
    const mission = quests.find(q=>q.id===chapter.mission)
    value.records[`${mission.id}@${mission.version}`] = {completedAt:3}
    value.records[independentBuildKey(mission)] = {independentAt:4,code:{transfer:'saved work'}}
    assert.equal(campaign(value).find(path=>path.chapter.id===chapter.id).restored,true)
  }
  assert.equal(campaign(value).filter(path=>path.restored).length,chapters.length)
  assert.equal(readProgressBackup(progressBackup({...value,active:founder})).progress.records[independentBuildKey(quests.find(q=>q.id==='courier-dispatch'))].code.transfer,'saved work')
})

test('saved progress keeps previously unlocked chapters and never earns the new assessments automatically', () => {
  const saved = surveyedProgress()
  const migrated = retainChapterAccess(chapters, quests, saved, founder)
  assert.deepEqual([...migrated.retainedChapterAccess].sort(), ['relayworks', 'signal-ridge', 'surveyors-trail'])
  assert.equal(step(migrated, 'mission-variant:courier-dispatch').state, 'available')
  assert.equal(campaign(migrated)[1].restored, false)
  assert.strictEqual(retainChapterAccess(chapters, quests, migrated, founder), migrated)
  assert.equal(step(migrated, 'reading:parse-relay-row').state, 'available')
  assert.equal(step(migrated, 'reading:query-readings').state, 'locked')

  let value = passChapterTest(saved, 'relayworks')
  value.records['relay-report-cli@1'] = { completedAt: 3 }
  value = retainChapterAccess(chapters, quests, value, founder)
  assert.deepEqual([...value.retainedChapterAccess].sort(), ['instrument-workshop', 'ledger-vault', 'relayworks', 'signal-ridge', 'surveyors-trail'])
  assert.equal(step(value, 'reading:query-readings').state, 'available')
  assert.equal(step(value, 'practice:skyport-courier').state, 'passed')
  assert.equal(step(value, 'reading:survey-window').state, 'available')
  assert.equal(step(value, 'reading:instrument-registry').state, 'available')
  assert.equal(step(value, 'mission:return-courier-survey').state, 'locked')
  assert.equal(step(value, 'mission:gauge-audit').state, 'locked')
})

test('upgrading a saved campaign preserves open chapters, never opening the new chapter on old evidence', () => {
  let saved = { ...empty(), track: 'beginner', retainedChapterAccess: [] }
  for (const chapter of chapters.slice(0, chapters.findIndex(chapter => chapter.id === "index-hall"))) {
    saved = passChapterTest(saved, chapter.id)
    saved.records[chapter.mission + '@1'] = { completedAt: 3, independentAt: 4, code: { transfer: 'earlier draft' } }
  }
  const migrated = retainChapterAccess(chapters, quests, saved, founder)
  assert.equal(step(migrated, 'reading:scale-inference-pixels').state, 'passed')
  assert.equal(step(migrated, 'mission-variant:release-loom-classifier').state, 'available')
  assert.equal(step(migrated, 'reading:rank-rare-terms').state, 'locked')
  assert.equal(migrated.records['release-loom-classifier@1'].code.transfer, 'earlier draft')
  assert.equal(migrated.records[independentBuildKey(quests.find(quest => quest.id === 'release-loom-classifier'))], undefined)
})

test('loading prefers the newer of the IndexedDB and recovery copies', () => {
  const old = { active: 'a', savedAt: 1 }
  const newer = { active: 'b', savedAt: 2 }
  assert.equal(newerCopy(newer, old), newer)
  assert.equal(newerCopy(old, newer), newer)
  assert.equal(newerCopy({ active: 'stored' }, { active: 'recovery' }).active, 'recovery')
  assert.equal(newerCopy(newer, undefined), newer)
  assert.equal(newerCopy(undefined, old), old)
  assert.equal(newerCopy(undefined, undefined), undefined)
})

test('a progress backup round-trips and rejects files that are not backups', () => {
  const value = { ...empty(), active: `reading:${founder}`, notes: { a: 'note' }, activeTest: { key: 'k', variant: 0 } }
  const restored = readProgressBackup(progressBackup(value, 5))
  assert.equal(restored.exportedAt, 5)
  assert.equal(restored.progress.notes.a, 'note')
  assert.equal(restored.progress.activeTest, undefined)
  for (const bad of ['{}', '[]', 'null', JSON.stringify({ format: 'broken-atlas-progress', version: 1, progress: { ...value, records: [] } }),
    JSON.stringify({ format: 'other', version: 1, progress: value }), JSON.stringify({ format: 'broken-atlas-progress', version: 2, progress: value })]) {
    assert.throws(() => readProgressBackup(bad), /not a Broken Atlas progress backup/)
  }
  assert.throws(() => readProgressBackup('not json'), SyntaxError)
})

test('a versioned chapter test keeps the earlier pass and stores new attempts separately', () => {
  assert.equal(chapter.test.version, 2)
  assert.ok(chapter.earlierTest)
  const state = value => campaign(value)[1].steps.find(item => item.id === testId).state
  const earlier = passChapterTest(empty(), chapter.id)
  assert.ok(earlier.assessments[testKey].passed)
  assert.equal(state(earlier), 'passed')
  const prepared = passChapterTest(empty(), chapter.id)
  delete prepared.assessments[testKey]
  assert.equal(state(prepared), 'available')
  earlier.assessments[`${testKey}/v2`] = { attempts: [fail] }
  assert.equal(state(earlier), 'passed')
  prepared.assessments[`${testKey}/v2`] = { attempts: [pass], passed: pass }
  assert.equal(state(prepared), 'passed')
})
