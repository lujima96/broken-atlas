import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { test } from 'node:test'

const chapters = JSON.parse(await readFile(new URL('../src/content/chapters.json', import.meta.url), 'utf8'))
const questions = chapters.flatMap(chapter => [chapter.test, ...chapter.cycles.flatMap(cycle => [cycle.quiz, ...(cycle.quizHistory ?? []), ...(cycle.earlierQuiz ? [cycle.earlierQuiz] : [])])]
  .flatMap(assessment => assessment.variants.flat()))

test('repaired explanations teach the correct rule instead of a distractor', () => {
  for (const [prompt, explanation] of [
    ['Why does assigning pair[1] = 8 fail', /Tuple slots cannot be reassigned/],
    ['What does activating a virtual environment change', /executable lookup/],
    ['Why record latency with a monotonic clock', /steady time source/],
    ['Which dimension of H identifies', /Batch cases occupy rows/],
    ['Why compare logits instead of class IDs', /full prediction vector/],
    ['What should a relevance label identify', /stable document ID/],
  ]) {
    const question = questions.find(item => item.prompt.startsWith(prompt))
    assert.ok(question, prompt)
    assert.match(question.feedback, explanation)
    assert.ok(!question.choices.includes(question.feedback), prompt)
  }
})
