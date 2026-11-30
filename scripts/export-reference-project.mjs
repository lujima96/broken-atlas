// Exercise the same ZIP format as the workspace, with reference implementations.
// Native reports are deliberately omitted: each clean extraction must generate one.
import { readFile, mkdir, writeFile, readdir } from 'node:fs/promises'
import { resolve, join } from 'node:path'
import { unzipSync } from 'fflate'
import { archiveProject } from '../src/projectArchive.mjs'

const [id, phase = 'practice', destination] = process.argv.slice(2)
if (!id || !['practice', 'transfer'].includes(phase) || !destination) {
  throw new Error('Usage: node scripts/export-reference-project.mjs QUEST_ID practice|transfer EMPTY_DESTINATION')
}
const root = new URL('../', import.meta.url)
const quests = JSON.parse(await readFile(new URL('src/content/ashen-reach.json', root), 'utf8'))
const quest = quests.find(quest => quest.id === id)
const task = phase === 'transfer' ? quest?.transfer : quest?.task
if (!task?.project) throw new Error('Choose a project quest.')
const files = { ...task.project.assets }
for (const name of [task.filename, ...Object.keys(task.project.files)]) {
  files[name] = await readFile(new URL(`authoring/solutions/${id}-${phase}/${name}`, root), 'utf8')
}
const target = resolve(destination)
await mkdir(target, { recursive: true })
if ((await readdir(target)).length) throw new Error('Use an empty destination; existing files are preserved.')
const zipped = archiveProject(task.project.archive, files)
await writeFile(join(target, 'project.zip'), zipped)
for (const [name, contents] of Object.entries(unzipSync(zipped))) {
  const file = resolve(target, name)
  if (!file.startsWith(target + '/')) throw new Error('Archive path escaped destination.')
  await mkdir(resolve(file, '..'), { recursive: true })
  await writeFile(file, contents)
}
console.log(join(target, task.project.archive))
