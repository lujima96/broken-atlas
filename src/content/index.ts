import type { z } from 'zod'
import content from './ashen-reach.json'
import type { curriculumSchema, taskSchema } from './schema.mjs'

export type Quest = z.infer<typeof curriculumSchema>[number]
export type CodingQuest = Exclude<Quest, { kind: 'delve' }>
export type Task = z.infer<typeof taskSchema>
export type Question = Task['explanation']
export const quests = content as Quest[]
export const founderQuest = 'skyport-courier'
export const beginnerQuest = quests[0].id
export const getQuest = (id: string) => quests.find(quest => quest.id === id)
export const solutions = import.meta.glob<string>('../../authoring/solutions/*-practice.py', {
  query: '?raw',
  import: 'default',
})
