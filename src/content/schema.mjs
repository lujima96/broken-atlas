import { z } from 'zod'

const name = z.string().min(1)
const slug = z.string().regex(/^[a-z][a-z0-9-]*$/)
const identifier = z.string().regex(/^[a-z][a-z0-9_]*$/)
const questionFields = {
  prompt: name,
  choices: z.array(name).min(2),
  answer: z.number().int().nonnegative(),
  feedback: name,
}
/** @param {{answer: number, choices: string[]}} question */
const hasAnswer = question => question.answer < question.choices.length
const question = z.object(questionFields).refine(hasAnswer)

export const taskSchema = z.object({
  filename: z.string().regex(/^[a-z][a-z0-9_]*\.py$/),
  entry: identifier.optional(),
  starter: name,
  objective: name,
  rules: z.array(name).min(1),
  cases: z.array(z.object({ name, args: z.array(z.json()).optional(), stdin: z.array(z.string()).optional(), expected: z.json(), invoke: identifier.optional(), usesHelper: identifier.optional() })).min(1),
  explanation: question,
  reflectionPrompt: name.optional(),
}).refine(task => task.entry
  ? task.cases.length >= 2 && task.cases.every(test => test.args !== undefined && test.stdin === undefined)
  : task.cases.every(test => test.args === undefined && typeof test.expected === 'string' && !test.invoke && !test.usesHelper)
)

const meta = {
  id: slug,
  chapter_id: slug,
  number: name,
  version: z.number().int().positive(),
  title: name,
  competency: name,
  story: name,
  effect: name,
  location: name,
}

const scaffolded = { ...meta, task: taskSchema, hints: z.tuple([name, name, name]) }
export const curriculumSchema = z.array(z.discriminatedUnion('kind', [
  z.object({
    ...scaffolded,
    kind: z.enum(['quest', 'boss']),
    concept: name,
    example: z.object({ code: name, note: name }),
    prediction: question,
    transfer: taskSchema,
  }),
  z.object({ ...scaffolded, kind: z.literal('exercise') }),
  z.object({ ...meta, kind: z.literal('delve'), concept: name, questions: z.array(question).min(2) }),
]))

const studyQuestion = z.object({ ...questionFields, reference: slug, topic: name, code: name.optional() }).refine(hasAnswer)
const assessment = z.object({
  version: z.number().int().positive().optional(),
  minimum: z.number().int().positive(),
  variants: z.array(z.array(studyQuestion).min(2)).min(2),
}).refine(assessment => assessment.variants.every(variant =>
  variant.length === assessment.variants[0].length && variant.length >= assessment.minimum
))

export const chapterSchema = z.array(z.object({
  id: slug,
  version: z.number().int().positive(),
  title: name,
  summary: name,
  effect: name,
  prerequisite: slug.nullable(),
  cycles: z.array(z.object({
    quest: slug,
    reading: z.object({
      title: name,
      topic: name,
      sections: z.array(z.object({ title: name, text: name, example: z.object({ code: name, input: z.array(z.string()).optional() }).optional() })).min(1),
      run: name,
    }),
    quiz: assessment,
    earlierQuiz: assessment.optional(),
    exercises: z.array(slug).optional(),
  })).min(1),
  test: assessment,
  mission: slug,
  review: slug.optional(),
}))
