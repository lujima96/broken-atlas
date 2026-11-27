import { readFile } from 'node:fs/promises'
import { curriculumSchema } from '../src/content/schema.mjs'

const curriculum = curriculumSchema.parse(JSON.parse(await readFile(new URL('../src/content/ashen-reach.json', import.meta.url), 'utf8')))
const initial = new Set()

for (const quest of curriculum) {
  if (initial.has(quest.id)) throw new Error(`Duplicate quest: ${quest.id}`)
  for (const id of quest.prerequisites) {
    if (!initial.has(id)) throw new Error(`${quest.id} depends on ${id}, which must be authored earlier.`)
  }
  initial.add(quest.id)

  if (quest.kind === 'delve') continue
  for (const [phase, task] of [['practice', quest.task], ['transfer', quest.transfer]]) {
    if (new Set(task.cases.map(test => test.name)).size !== task.cases.length) throw new Error(`${quest.id} ${phase} has duplicate case names.`)
    await readFile(new URL(`../authoring/solutions/${quest.id}-${phase}.py`, import.meta.url))
  }
}

console.log(`Validated ${curriculum.length} versioned quests.`)
