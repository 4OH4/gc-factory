// Runs the batch workflow (scripts/workflows/batch.js) under Node with stub Workflow tool
// functions, and prints { calls, result, logs, problems, stageErrors } as JSON.
//
//   node tests/workflow_harness.mjs <scenario.json> [script.js]
//
// A scenario is { "args": {...}, "answers": { "<kind>:<task>:<n>": <answer> },
// "delays": { "<kind>:<task>:<n>": <turns> } }. <kind> is the call's agentType, or "step"
// for a call with none or of the step agent's type, `gc-factory:step`; <n> counts that kind's calls for that task from 1. The task comes
// from the call's label, which names it as "task <n>" (or "REVIEW.md" for the item that
// handles a review's REVIEW.md lines, keyed "review-md").
//
// Every call gets an answer in the shape the real agent or command gives. A scenario's
// answer is merged into that default (objects key by key, arrays replaced); `null` makes
// the call return null, as a skipped or dead agent does, and `{ "$throw": "<message>" }`
// makes it throw. The judgement call has no default.
//
// The stubs keep what the real tool does that the script depends on: the body runs as an
// async function (top-level await and return); `pipeline` runs items independently and a
// stage that throws drops its item to null; `parallel` gives null for a thunk that throws;
// Date.now(), argless new Date() and Math.random() throw; each answer is checked against the
// call's schema, which the real tool enforces. Anything else wrong goes in `problems`.

import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const scenarioPath = process.argv[2]
const scriptPath = process.argv[3] ?? join(HERE, '..', 'scripts', 'workflows', 'batch.js')
const scenario = JSON.parse(readFileSync(scenarioPath, 'utf8'))
const source = readFileSync(scriptPath, 'utf8')

const WORKTREES = '/repo/.claude/worktrees'
const MAX_CALLS = 200 // a runaway loop fails the scenario instead of hanging it
const answers = scenario.answers ?? {}
const delays = scenario.delays ?? {}
const calls = []
const logs = []
const problems = []
const stageErrors = []
const counts = {}
let clock = 0

function taskOf(label) {
  const text = String(label ?? '')
  if (/review[ .-]?md/i.test(text)) return 'review-md'
  const match = text.match(/\btask\s*#?(\d+)/i)
  return match ? Number(match[1]) : null
}

function prFor(task) {
  const item = (scenario.args?.tasks ?? []).find((t) => t && t.task === task)
  if (item && typeof item.pr === 'number') return item.pr
  return typeof task === 'number' ? 100 + task : 900
}

// A command line's words as a POSIX shell splits them: single quotes, double quotes and
// backslash escapes. `balanced` is false when a quote never closes or a backslash ends it.
function shellWords(text) {
  const words = []
  let word = null
  let quote = null
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    const escapes = c === '\\' && quote !== "'" && (!quote || /["\\$]/.test(text[i + 1] ?? ''))
    if (escapes) {
      if (i + 1 === text.length) return { words, balanced: false }
      word = (word ?? '') + text[++i]
    } else if (quote) {
      if (c === quote) quote = null
      else word += c
    } else if (c === '"' || c === "'") {
      quote = c
      word ??= ''
    } else if (/\s/.test(c)) {
      if (word !== null) words.push(word)
      word = null
    } else word = (word ?? '') + c
  }
  if (word !== null) words.push(word)
  return { words, balanced: quote === null }
}

// The command a step agent is told to run, read from the first backticked
// `gc-factory workflow step ...` in its prompt, as the shell and then the real argparse read
// it: one path per --settle, one branch per --free; a word it wouldn't accept goes in `refused`.
function stepCommand(prompt) {
  const found = String(prompt).match(/`(gc-factory workflow step[^`]*)`/)
  if (!found) return null
  const split = shellWords(found[1])
  const words = split.words
    .slice(3)
    .flatMap((w) => (/^--[a-z-]+=/.test(w) ? [w.slice(0, w.indexOf('=')), w.slice(w.indexOf('=') + 1)] : [w]))
  const command = { text: found[1].trim(), usage: false, settle: [], free: [], deliver: null, markReady: false, wait: false, refused: [] }
  command.balanced = split.balanced
  for (let i = 0; i < words.length; i++) {
    const word = words[i]
    if (word === '--usage') command.usage = true
    else if (word === '--mark-ready') command.markReady = true
    else if (word === '--wait') command.wait = true
    else if (word === '--settle') command.settle.push(words[++i])
    else if (word === '--free') command.free.push(words[++i])
    else if (word === '--deliver') command.deliver = Number(words[++i])
    else command.refused.push(word)
  }
  return command
}

function releaseFor(worktree, task) {
  return {
    worktree,
    leftover: null,
    clean: true,
    branch: `task-${task}-x`,
    head: '1111111111111111111111111111111111111111',
    files: [],
    unpushed: [],
  }
}

// A build agent told to take the usage reading (`gc-factory workflow step --usage`, as a fresh
// task's first one is) answers with a clean reading, as the step command prints it.
function cleanReading() {
  const parallel = typeof scenario.args?.parallel === 'number' ? scenario.args.parallel : 3
  return { pause: false, parallel, unavailable: false, line: 'five-hour window 20% used' }
}

function defaultAnswer(kind, task, n, command, prompt) {
  const name = kind.replace(/^gc-factory:/, '')
  const worktree = `${WORKTREES}/wf_run-${name}-${task}-${n}`
  if (kind === 'step') {
    if (!command) return null
    let deliver = null
    if (command.deliver !== null) {
      const pr = command.deliver
      deliver = {
        ran: true,
        stage: 'ready-for-delivery-review',
        outcome: command.markReady ? 'ready' : 'merged',
        lastLine: command.markReady ? `ready for the owner: PR #${pr}` : `merged PR #${pr}`,
        confirmLater: [],
        waiting: false,
      }
    }
    return {
      usage: command.usage
        ? cleanReading()
        : null,
      settled: command.settle.map((path) => ({
        worktree: path,
        state: 'removed',
        branch: null,
        files: [],
        unpushed: [],
        leftover: null,
      })),
      deliver,
    }
  }
  const reading = /`gc-factory workflow step --usage`/.test(String(prompt)) ? { usage: cleanReading() } : {}
  if (kind === 'gc-factory:test-author') {
    return {
      ...reading,
      status: 'committed',
      branch: `task-${task}-x`,
      sha: '2222222222222222222222222222222222222222',
      worktree,
      release: releaseFor(worktree, task),
      note: '',
    }
  }
  if (kind === 'gc-factory:worker') {
    return {
      ...reading,
      status: 'pr-opened',
      pr: prFor(task),
      branch: `task-${task}-x`,
      worktree,
      release: releaseFor(worktree, task),
      note: '',
      friction: [],
    }
  }
  if (kind === 'gc-factory:reviewer') {
    return {
      verdict: 'clean',
      reviewedSha: '3333333333333333333333333333333333333333',
      worktree,
      defects: [],
      needsHuman: [],
      notes: [],
      reviewMdLines: [],
    }
  }
  return undefined // the judgement call: the scenario must answer it
}

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v)

function merge(base, given) {
  if (!isObject(base) || !isObject(given)) return given
  const out = { ...base }
  for (const [k, v] of Object.entries(given)) out[k] = merge(base[k], v)
  return out
}

function hasType(value, type) {
  if (type === 'null') return value === null
  if (type === 'array') return Array.isArray(value)
  if (type === 'object') return isObject(value)
  if (type === 'integer') return Number.isInteger(value)
  return typeof value === type
}

// The JSON Schema keywords an answer schema needs; unknown keywords are ignored.
function validate(value, schema, path, errors) {
  if (!isObject(schema)) return
  for (const key of ['anyOf', 'oneOf']) {
    if (Array.isArray(schema[key]) && !schema[key].some((s) => check(value, s).length === 0)) {
      errors.push(`${path}: matches none of ${key}`)
    }
  }
  if (Array.isArray(schema.enum) && !schema.enum.includes(value)) {
    errors.push(`${path}: ${JSON.stringify(value)} is not one of ${JSON.stringify(schema.enum)}`)
  }
  if (schema.type !== undefined) {
    const types = [].concat(schema.type)
    if (!types.some((t) => hasType(value, t))) {
      errors.push(`${path}: ${JSON.stringify(value)} is not ${types.join(' or ')}`)
      return
    }
  }
  if (isObject(value)) {
    for (const key of schema.required ?? []) {
      if (!(key in value)) errors.push(`${path}.${key}: required`)
    }
    for (const [key, item] of Object.entries(value)) {
      if (isObject(schema.properties) && key in schema.properties) {
        validate(item, schema.properties[key], `${path}.${key}`, errors)
      } else if (schema.additionalProperties === false) {
        errors.push(`${path}.${key}: not allowed by the schema`)
      } else if (isObject(schema.additionalProperties)) {
        validate(item, schema.additionalProperties, `${path}.${key}`, errors)
      }
    }
  }
  if (Array.isArray(value) && isObject(schema.items)) {
    value.forEach((item, i) => validate(item, schema.items, `${path}[${i}]`, errors))
  }
}

function check(value, schema) {
  const errors = []
  validate(value, schema, '$', errors)
  return errors
}

const tick = () => new Promise((resolve) => setTimeout(resolve, 0))

async function agent(prompt, opts = {}) {
  if (calls.length >= MAX_CALLS) {
    problems.push(`more than ${MAX_CALLS} agent calls`)
    throw new Error('agent call limit reached')
  }
  const kind = opts.agentType === 'gc-factory:step' ? 'step' : (opts.agentType ?? 'step')
  const task = taskOf(opts.label)
  const counter = `${kind}:${task}`
  counts[counter] = (counts[counter] ?? 0) + 1
  const n = counts[counter]
  const key = `${kind}:${task}:${n}`
  const command = kind === 'step' ? stepCommand(prompt) : null
  const { schema, ...shown } = opts
  const call = { key, kind, task, n, prompt: String(prompt), opts: shown, schema, command, started: ++clock, ended: null }
  calls.push(call)
  if (task === null) problems.push(`${key}: the label ${JSON.stringify(opts.label)} names no task`)
  if (kind === 'step' && !command) problems.push(`${key}: the step prompt names no \`gc-factory workflow step\` command`)
  if (command && !command.balanced) problems.push(`${key}: unbalanced quote in ${command.text}`)
  if (command?.refused.length) problems.push(`${key}: \`gc-factory workflow step\` would refuse ${command.refused.join(' ')}`)
  if (command && command.deliver !== null && !Number.isInteger(command.deliver)) problems.push(`${key}: --deliver needs a PR number`)
  if (command?.markReady && command.deliver === null) problems.push(`${key}: --mark-ready needs --deliver`)
  if (command?.wait && command.deliver === null) problems.push(`${key}: --wait needs --deliver`)
  if (command && !command.usage && !command.settle.length && !command.free.length && command.deliver === null) {
    problems.push(`${key}: \`gc-factory workflow step\` needs one of --usage, --settle, --free, --deliver`)
  }
  if (!isObject(schema) || schema.type !== 'object') problems.push(`${key}: no object schema`)
  let answer = defaultAnswer(kind, task, n, command, prompt)
  const thrown = answers[key]?.$throw
  if (thrown === undefined && Object.hasOwn(answers, key)) {
    answer = answers[key] === null ? null : merge(answer ?? {}, answers[key])
  } else if (thrown === undefined && answer === undefined) {
    problems.push(`${key}: the scenario has no answer for this call`)
    answer = null
  }
  for (let i = 0; i < (delays[key] ?? 1); i++) await tick()
  if (thrown !== undefined) {
    call.ended = ++clock
    throw new Error(thrown)
  }
  if (answer !== null && isObject(schema)) {
    for (const error of check(answer, schema)) problems.push(`${key}: the answer fails the schema: ${error}`)
  }
  call.ended = ++clock
  return answer === null ? null : JSON.parse(JSON.stringify(answer))
}

async function pipeline(items, ...stages) {
  return Promise.all(
    items.map(async (item, index) => {
      let value = item
      for (const stage of stages) {
        try {
          value = await stage(value, item, index)
        } catch (err) {
          stageErrors.push(String(err?.stack ?? err))
          return null
        }
      }
      return value
    }),
  )
}

async function parallel(thunks) {
  return Promise.all(
    thunks.map(async (thunk) => {
      try {
        return await thunk()
      } catch (err) {
        stageErrors.push(String(err?.stack ?? err))
        return null
      }
    }),
  )
}

const unavailable = (what) => () => {
  throw new Error(`${what} is unavailable in a workflow`)
}
const SafeDate = new Proxy(Date, {
  construct(target, given) {
    if (given.length === 0) unavailable('new Date()')()
    return new target(...given)
  },
  get(target, prop) {
    return prop === 'now' ? unavailable('Date.now()') : Reflect.get(target, prop)
  },
})
const SafeMath = Object.create(Math, { random: { value: unavailable('Math.random()') } })

if (!/^export const meta = \{/m.test(source)) problems.push('the script does not begin with `export const meta = {`')
const body = source.replace(/^export\s+const\s+meta\s*=/m, 'const meta =')
const AsyncFunction = Object.getPrototypeOf(async () => {}).constructor
const run = new AsyncFunction(
  'agent', 'pipeline', 'parallel', 'phase', 'log', 'args', 'budget', 'workflow', 'Date', 'Math',
  body,
)
const budget = { total: null, spent: () => 0, remaining: () => Infinity }
let result = null
try {
  result = await run(
    agent,
    pipeline,
    parallel,
    () => {},
    (line) => logs.push(String(line)),
    scenario.args === undefined ? undefined : JSON.parse(JSON.stringify(scenario.args)),
    budget,
    unavailable('workflow()'),
    SafeDate,
    SafeMath,
  )
} catch (err) {
  problems.push(`the script threw: ${err?.stack ?? err}`)
}
process.stdout.write(JSON.stringify({ calls, result, logs, problems, stageErrors }))
