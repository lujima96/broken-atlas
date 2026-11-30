import type { z } from 'zod'
import content from './ashen-reach.json'
import chapterContent from './chapters.json'
import learningContent from './learning.json'
import type { chapterSchema, curriculumSchema, taskSchema, learningSchema } from './schema.mjs'

export type Quest = z.infer<typeof curriculumSchema>[number]
export type CodingQuest = Exclude<Quest, { kind: 'delve' }>
export type ConceptQuest = Exclude<CodingQuest, { kind: 'exercise' }>
export type Task = z.infer<typeof taskSchema>
export type Question = Task['explanation']
export type Chapter = z.infer<typeof chapterSchema>[number]
export type Cycle = Chapter['cycles'][number]
export type Assessment = Chapter['test']
export type StudyQuestion = Assessment['variants'][number][number]
export const chapters = chapterContent as Chapter[]
export type LearningContent = z.infer<typeof learningSchema>
export const learningContentData = learningContent as LearningContent
export const quests = content as Quest[]
export const founderQuest = 'skyport-courier'
export const beginnerQuest = quests[0].id
export const getQuest = (id: string) => quests.find(quest => quest.id === id)
export const solutions = import.meta.glob<string>('../../authoring/solutions/*-practice.py', {
  query: '?raw',
  import: 'default',
})

export const projectSolutions = import.meta.glob<string>('../../authoring/solutions/*-practice/*.{py,md}', {
  query: '?raw',
  import: 'default',
})
