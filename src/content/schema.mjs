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

const pythonFile = z.string().regex(/^[a-z][a-z0-9_]*\.py$/)
const projectPath = z.string().regex(/^(?:[a-z][a-z0-9_-]*\/)*(?:[a-z][a-z0-9_-]*(?:\.[a-z][a-z0-9]*)?|README\.md)$/)
const editableFile = z.union([pythonFile, z.literal('README.md')])
const projectFiles = z.record(projectPath, z.string())
const reportFile = z.string().regex(/^[a-z][a-z0-9_-]*\.json$/)
const projectAssets = z.record(z.union([
  projectPath,
  z.enum(['Dockerfile', '.dockerignore', '.gitignore', '.github/workflows/ci.yml']),
]), z.string())
const httpRequest = z.object({
  method: z.enum(['GET', 'POST', 'PUT', 'DELETE']),
  path: z.string().startsWith('/'),
  body: z.json().optional(),
  raw: z.string().optional(),
  reopen: z.boolean().optional(),
}).refine(request => request.body === undefined || request.raw === undefined)
const httpPlan = z.object({ module: identifier, factory: identifier, requests: z.array(httpRequest).min(1) })
const httpResponse = z.object({ status: z.number().int().min(100).max(599), body: z.json(), allow: z.string().optional() })
const projectCase = z.discriminatedUnion('type', [
  z.object({ type: z.literal('command'), argv: z.array(z.string()), fixtures: projectFiles.optional() }),
  z.object({ type: z.literal('unittest'), module: identifier, defect: projectFiles.optional() }),
  z.object({ type: z.literal('readme'), lines: z.array(name).min(1) }),
  httpPlan.extend({ type: z.literal('http') }),
])
const caseSchema = z.object({
  name, args: z.array(z.json()).optional(), stdin: z.array(z.string()).optional(), expected: z.json(),
  invoke: identifier.optional(), usesHelper: identifier.optional(), project: projectCase.optional(),
})
const commandResult = z.object({ stdout: z.string(), stderr: z.string(), status: z.number().int() })

export const taskSchema = z.object({
  filename: pythonFile,
  entry: identifier.optional(),
  starter: z.string(),
  numericTolerance: z.number().positive().max(0.001).optional(),
  independentFiles: z.array(pythonFile).min(1).optional(),
  objective: name,
  rules: z.array(name).min(1),
  cases: z.array(caseSchema).min(1),
  packages: z.array(z.enum(['sqlite3', 'numpy', 'pandas', 'scikit-learn'])).min(1).optional(),
  project: z.object({
    archive: slug,
    files: z.record(editableFile, z.string()),
    assets: projectAssets.optional(),
    argv: z.array(z.string()),
    demo: httpPlan.optional(),
    runReport: z.object({ filename: reportFile, command: name }).optional(),
  }).optional(),
  explanation: question,
  reflectionPrompt: name.optional(),
}).refine(task => {
  const initialFiles = { [task.filename]: task.starter, ...task.project?.files }
  if (task.independentFiles && (new Set(task.independentFiles).size !== task.independentFiles.length ||
      task.independentFiles.some(file => !Object.hasOwn(initialFiles, file) || initialFiles[file].trim()))) return false
  if (task.project) {
    const files = new Set([task.filename, ...Object.keys(task.project.files)])
    if (task.entry || Object.hasOwn(task.project.files, task.filename) ||
        Object.keys(task.project.assets ?? {}).some(file => files.has(file))) return false
    if (task.project.demo && !files.has(`${task.project.demo.module}.py`)) return false
    if (task.project.runReport && Object.hasOwn(task.project.assets ?? {}, task.project.runReport.filename)) return false
    return task.cases.every(test => {
      const project = test.project
      if (!project || test.args || test.stdin || test.invoke || test.usesHelper) return false
      if (project.type === 'command') return commandResult.safeParse(test.expected).success &&
        Object.keys(project.fixtures ?? {}).every(file => !files.has(file))
      if (project.type === 'unittest') return (files.has(`${project.module}.py`) ||
        Object.hasOwn(task.project?.assets ?? {}, `${project.module}.py`)) &&
        Object.keys(project.defect ?? {}).every(file => file !== `${project.module}.py` && files.has(file)) &&
        test.expected === (project.defect ? 'catches defect' : 'passes')
      if (project.type === 'http') return files.has(`${project.module}.py`) &&
        z.array(httpResponse).length(project.requests.length).safeParse(test.expected).success
      return files.has('README.md') && test.expected === 'documented'
    })
  }
  return task.entry
    ? task.cases.length >= 2 && task.cases.every(test => test.args !== undefined && test.stdin === undefined && !test.project)
    : task.cases.every(test => test.args === undefined && typeof test.expected === 'string' && !test.invoke && !test.usesHelper && !test.project)
})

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

const studyQuestion = z.object({
  ...questionFields, reference: slug, topic: name, code: name.optional(),
  choiceOrder: z.array(z.number().int().nonnegative()).optional(),
}).refine(hasAnswer).refine(({ choiceOrder, choices }) => !choiceOrder ||
  (choiceOrder.length === choices.length && new Set(choiceOrder).size === choices.length &&
    choiceOrder.every(index => index < choices.length)))
const assessment = z.object({
  version: z.number().int().positive().optional(),
  format: z.literal('diagnostic').optional(),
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
  stage: name.optional(),
  cycles: z.array(z.object({
    quest: slug,
    reading: z.object({
      title: name,
      topic: name,
      sections: z.array(z.object({ title: name, text: name, example: z.object({ code: name, input: z.array(z.string()).optional() }).optional() })).min(1),
      run: name,
      checkpoint: z.object({ prompt: name, reasoning: name }),
    }),
    quiz: assessment,
    earlierQuiz: assessment.optional(),
    quizHistory: z.array(assessment).optional(),
    exercises: z.array(slug).optional(),
  })).min(1),
  test: assessment,
  earlierTest: assessment.optional(),
  mission: slug,
  review: slug.optional(),
  interview: z.array(name).min(3).optional(),
}))

const readingSection = z.object({ title: name, text: name,
  example: z.object({ code: name, input: z.array(z.string()).optional() }).optional(),
  trace: z.object({ columns: z.array(name).min(2), rows: z.array(z.array(z.string())).min(1) }).optional(),
})
export const learningSchema = z.object({
  lessons: z.record(slug, z.object({ sections: z.array(readingSection).min(1),
    labs: z.array(z.object({ id: slug, title: name, task: taskSchema, solution: name })).min(1),
  })),
  reviews: z.array(z.object({ id: slug, title: name, sources: z.array(slug).min(2),
    questions: z.array(z.object({ ...questionFields, code: name.optional() }).refine(hasAnswer)).min(3), task: taskSchema, solution: name,
  })).min(1),
  demonstrations: z.record(slug, z.object({ title: name, task: taskSchema, solution: name,
    walkthrough: z.array(name).length(3),
  })),
})
