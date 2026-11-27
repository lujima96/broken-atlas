import { z } from 'zod'

const name = z.string().min(1)
const identifier = z.string().regex(/^[a-z][a-z0-9_]*$/)
const question = z.object({
  prompt: name,
  choices: z.array(name).min(2),
  answer: z.number().int().nonnegative(),
  feedback: name,
}).refine(question => question.answer < question.choices.length)

export const taskSchema = z.object({
  filename: z.string().regex(/^[a-z][a-z0-9_]*\.py$/),
  entry: identifier,
  starter: name,
  objective: name,
  rules: z.array(name).min(1),
  cases: z.array(z.object({ name, args: z.array(z.json()), expected: z.json(), invoke: identifier.optional(), usesHelper: identifier.optional() })).min(2),
  explanation: question,
  reflectionPrompt: name.optional(),
})

const meta = {
  id: z.string().regex(/^[a-z][a-z0-9-]*$/),
  module_id: z.literal('ashen-reach'),
  number: name,
  version: z.number().int().positive(),
  prerequisites: z.array(name),
  title: name,
  competency: name,
  story: name,
  effort: z.number().int().positive(),
  effect: name,
  location: name,
}

export const curriculumSchema = z.array(z.discriminatedUnion('kind', [
  z.object({
    ...meta,
    kind: z.enum(['quest', 'boss']),
    concept: name,
    example: z.object({ code: name, note: name }),
    prediction: question,
    task: taskSchema,
    hints: z.tuple([name, name, name]),
    transfer: taskSchema,
  }),
  z.object({ ...meta, kind: z.literal('delve'), concept: name, questions: z.array(question).min(2) }),
]))
