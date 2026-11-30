import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { test } from 'node:test'
import ts from 'typescript'

const read = async path => readFile(new URL(path, import.meta.url), 'utf8')
const { outputText } = ts.transpileModule(await read('../src/learning.ts'), {
  compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ESNext },
})
const { checksCurrent, finishDemonstration, finishReview, reviewAvailability } = await import('data:text/javascript;base64,'+Buffer.from(outputText).toString('base64'))
const { progressBackup, readProgressBackup } = await import('../src/progressBackup.mjs')
const learning = JSON.parse(await read('../src/content/learning.json'))
const chapters = JSON.parse(await read('../src/content/chapters.json'))
const quests = JSON.parse(await read('../src/content/ashen-reach.json'))
const day = 86400000
const empty = () => ({ active:'skyport-courier', track:'founder', records:{}, assessments:{}, readings:{}, notes:{} })
const checked = total => ({ code:'checked source', startedAt:1, checks:{code:'checked source',passed:total,total,at:2} })

test('a demonstration needs current code, all checks, a walkthrough, and explicit help disclosure', () => {
  const record = {...checked(4),walkthrough:['trace','failure evidence','project tradeoff'],helpUsed:false}
  for (const broken of [
    {...record,code:'edited after checking'}, {...record,checks:{...record.checks,passed:3}},
    {...record,walkthrough:['trace','','tradeoff']}, {...record,helpUsed:undefined}, {...record,startedAt:11},
  ]) assert.throws(() => finishDemonstration(broken,4,10))
  const done = finishDemonstration(record,4,10)
  assert.equal(done.evidence.helpUsed,false)
  const edited = {...done,code:'new draft',walkthrough:['new','draft','text']}
  assert.equal(checksCurrent(edited,4),false)
  assert.equal(edited.evidence.code,'checked source')
  assert.deepEqual(edited.evidence.walkthrough,['trace','failure evidence','project tradeoff'])
  assert.equal(finishDemonstration({...record,helpUsed:true},4,10).evidence.helpUsed,true)
  const progress = {...empty(),learning:{'demo:ember-road':done}}
  assert.deepEqual(readProgressBackup(progressBackup(progress)).progress.learning,progress.learning)
})

test('learning backups reject malformed evidence and preserve pre-revision progress', () => {
  assert.deepEqual(readProgressBackup(progressBackup(empty())).progress.records,{})
  const good = {...checked(3),walkthrough:['a','b','c'],helpUsed:false}
  const done = finishDemonstration(good,3,10)
  for (const record of [
    {...done,answers:['bad']}, {...done,checks:{...done.checks,passed:9}},
    {...done,evidence:{...done.evidence,walkthrough:['a']}},
    {...done,evidence:{...done.evidence,helpUsed:'false'}},
    {...done,attempts:[{at:2,score:9,total:4}]}, {...done,nextDueAt:-1},
  ]) assert.throws(() => readProgressBackup(progressBackup({...empty(),learning:{x:record}})))
})

test('reviews require learned sources and become due by elapsed time or later chapters', () => {
  const review = learning.reviews[0]
  const progress = empty()
  assert.equal(reviewAvailability(review,chapters,quests,progress,day*10).available,false)
  function complete(id) {
    const chapter = chapters.find(chapter => chapter.id===id)
    const quest = quests.find(quest => quest.id===chapter.mission)
    progress.records[`${quest.id}@${quest.version}/independent-build@1`] = {independentAt:day}
  }
  review.sources.forEach(complete)
  assert.equal(reviewAvailability(review,chapters,quests,progress,day*2).due,false)
  assert.equal(reviewAvailability(review,chapters,quests,progress,day*4).due,true)
  complete(chapters[3].id)
  assert.equal(reviewAvailability(review,chapters,quests,progress,day*2).due,true)
  progress.learning = {[`review:${review.id}`]:{attempts:[{at:day*2,score:4,total:4}],nextDueAt:day*9}}
  assert.equal(reviewAvailability(review,chapters,quests,progress,day*3).due,false)
})

test('review success spaces repetitions; misses and help schedule tomorrow', () => {
  const review = learning.reviews[0]
  const record = {...checked(review.task.cases.length),answers:review.questions.map(q=>q.answer)}
  for (const bad of [{...record,answers:[null,null,null]}, {...record,code:'unchecked change'}, {...record,answers:[99,99,99]}]) {
    assert.throws(()=>finishReview(bad,review,day))
  }
  let done = finishReview(record,review,day)
  assert.equal(done.nextDueAt,day*4)
  assert.throws(() => finishReview(done,review,day*4))
  const early = finishReview({...done,checks:{...done.checks,at:day*2}},review,day*2)
  assert.equal(early.streak,1)
  assert.equal(early.nextDueAt,day*4)
  done = finishReview({...done,checks:{...done.checks,at:day*4}},review,day*4)
  assert.equal(done.nextDueAt,day*11)
  const missed = finishReview({...done,checks:{...done.checks,at:day*11},answers:review.questions.map(q=>(q.answer+1)%q.choices.length)},review,day*11)
  assert.equal(missed.nextDueAt,day*12)
  assert.equal(missed.streak,0)
  assert.equal(finishReview({...done,checks:{...done.checks,at:day*11},solutionSeen:true},review,day*11).nextDueAt,day*12)
})
