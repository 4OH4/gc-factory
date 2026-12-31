export const meta = {
  name: 'batch',
  description: 'Take each task of a batch through test author, worker, review and delivery',
  whenToUse: 'The lead runs it by name, gc-factory:batch, with the batch as args',
  phases: [
    { title: 'Steps', detail: 'usage readings, settling worktrees and delivery' },
    { title: 'Build', detail: 'test authors and workers' },
    { title: 'Review', detail: 'independent reviews' },
    { title: 'Judgement', detail: 'a delivery-manager call where a stage does not come back clean' },
  ],
}

// The batch workflow (task #229, decision record 0062). The plugin's manifest registers
// this folder, so the lead runs the workflow by name, `gc-factory:batch`, with the batch as
// `args` (relies on CC-18: no prompt in auto mode; CC-28: a plugin workflow run by name).
// Each task moves through its stages on its own. The script has no clock, shell or files, so a
// step agent runs `gc-factory workflow step` between stages (a fresh task's first build agent
// takes its own usage reading), and a model is called only for the work and for one judgement
// call where a stage doesn't come back clean. Every prompt and option comes from `args` and
// earlier answers, so a resumed run would replay the same calls.

// A carried item's `from` stage, and where it starts.
const FROM = { 'tests-committed': 'worker', 'needs-review': 'review', rework: 'judge', 'ci-failing': 'judge' }
Object.assign(FROM, { 'ready-for-delivery-review': 'deliver', 'ready-to-merge': 'deliver' })
const MAX_JUDGEMENTS = 6 // per item: a loop of judgement calls escalates rather than spinning
const MAX_WAITS = 60 // per delivery: each wait is about 8 minutes, so about 8 hours
const isNumber = (v) => Number.isInteger(v) && v > 0

function invalid(a) {
  if (!a || typeof a !== 'object' || Array.isArray(a)) return 'args must be an object'
  if (!Array.isArray(a.tasks) || !a.tasks.length) return 'args.tasks must be a list of tasks'
  if (!Array.isArray(a.consuming) || !a.consuming.every(isNumber)) return 'args.consuming must be a list of task numbers'
  if (!isNumber(a.parallel)) return 'args.parallel must be a whole number of 1 or more'
  const seen = new Set()
  for (const t of a.tasks) {
    if (!t || typeof t !== 'object' || !isNumber(t.task)) return 'each task needs a task number'
    const at = `task ${t.task}`
    if (seen.has(t.task)) return `${at} is listed twice`
    seen.add(t.task)
    if (typeof t.testFirst !== 'boolean') return `${at}: testFirst must be true or false`
    if (t.risk !== 'high' && t.risk !== 'normal') return `${at}: risk must be "high" or "normal"`
    if (t.pr !== undefined && !isNumber(t.pr)) return `${at}: pr must be a PR number`
    if (t.branch !== undefined && !/^[\w./-]+$/.test(typeof t.branch === 'string' ? t.branch : '')) {
      return `${at}: branch must be a branch name`
    }
    if (t.from === undefined) continue
    if (!Object.keys(FROM).includes(t.from)) return `${at}: from must be one of ${Object.keys(FROM).join(', ')}`
    const needs = t.from === 'tests-committed' ? 'branch' : 'pr'
    if (t[needs] === undefined) return `${at}: from ${t.from} needs ${needs}`
  }
  return null
}

const problem = invalid(args)
if (problem) return { error: problem }

// The answer schemas. The step agent's is the JSON `gc-factory workflow step` prints (#256).
const STR = { type: 'string' }
const STRS = { type: 'array', items: STR }
const BOOL = { type: 'boolean' }
const MAYBE = { type: ['string', 'null'] }
const object = (properties, { nullable = false, optional = [] } = {}) => ({
  type: nullable ? ['object', 'null'] : 'object',
  properties,
  required: Object.keys(properties).filter((key) => !optional.includes(key)),
})
const RELEASE = object(
  { worktree: STR, leftover: MAYBE, clean: BOOL, branch: MAYBE, head: STR, files: STRS, unpushed: STRS },
  { nullable: true },
)
const STATE = { enum: ['removed', 'left', 'missing', 'locked', 'refused'] }
const SETTLED = object(
  { worktree: STR, state: STATE, branch: MAYBE, files: STRS, unpushed: STRS, leftover: MAYBE, note: STR, branch_error: STR },
  { optional: ['note', 'branch_error'] },
)
const STEP = object({
  usage: object({ pause: BOOL, parallel: { type: 'integer' }, unavailable: BOOL, line: STR }, { nullable: true }),
  settled: { type: 'array', items: SETTLED },
  deliver: object(
    { ran: BOOL, stage: STR, outcome: { enum: ['merged', 'ready', 'stopped', null] }, lastLine: STR, confirmLater: STRS, waiting: BOOL },
    { nullable: true, optional: ['waiting'] },
  ),
})
const TEST_AUTHOR = object(
  { status: { enum: ['committed', 'not-needed', 'blocked', 'paused'] }, usage: STEP.properties.usage, branch: MAYBE, sha: MAYBE, worktree: STR, release: RELEASE, note: STR },
  { optional: ['release', 'usage'] },
)
const PR = { type: ['integer', 'null'] }
const WORKER = object(
  { status: { enum: ['pr-opened', 'oversized', 'blocked', 'paused'] }, usage: STEP.properties.usage, pr: PR, branch: MAYBE, worktree: STR, release: RELEASE, note: STR, friction: STRS },
  { optional: ['release', 'usage'] },
)
const VERDICT = { enum: ['clean', 'defects', 'needs-human'] }
const REVIEWER = object({
  verdict: VERDICT, reviewedSha: STR, worktree: STR, defects: STRS, needsHuman: STRS, notes: STRS, reviewMdLines: STRS,
})
const ACTION = { enum: ['rework', 'second-review', 'review', 'deliver', 'mark-ready', 'accept', 'escalate', 'park'] }
const REVIEWED = ['rework', 'second-review', 'review'] // the actions that lead to a review
const JUDGEMENT = object({ action: ACTION, instructions: STR, reason: STR })

// relies on CC-19: a workflow agent's clean-tree hook can't send it back once it has answered,
// so each build agent releases its own worktree and reports what it left.
const RELEASE_STEP =
  'Last, run `gc-factory workflow release` in your worktree. If it says `clean: false`, switch back to your branch, commit and push what belongs to the task, delete scratch, and run it again. Put its final output in `release`.'
const CONSUMING = `Consuming tasks: ${args.consuming.map((n) => `#${n}`).join(', ') || 'none'}.`

const out = { merged: [], ready: [], open: [], escalated: [], notStarted: [], confirmLater: [], notes: [], friction: [] }
const reviewMd = []
const waiting = []
let building = 0 // tasks in their build stages, a queued build agent included
let limit = args.parallel
let paused = null // the usage line that paused the batch
let unavailableNoted = false
let readings = 0 // readings started, so far
let appliedReading = 0 // the newest reading whose limit is in force

// Pacing: a task holds a slot from its first build agent until its worker answers.
function wake() {
  for (; waiting.length && building < limit; building++) waiting.shift()()
}
function takeSlot(front) {
  const slot = new Promise((resolve) => (front ? waiting.unshift(resolve) : waiting.push(resolve)))
  wake() // counts the slot at once when one is free, so tasks start in args order
  return slot
}
function giveSlot(st) {
  if (st.slot) building--
  st.slot = false
  wake()
}

// Ends an item: thrown, and turned into its result entry at the end of `runItem`.
const stop = (list, text) => {
  throw { stop: list, text }
}
const quote = (word) => (/^[\w@%+=:,./-]+$/.test(word) ? word : `'${word.replace(/'/g, `'\\''`)}'`)
const worktreeOf = (answer) => answer.worktree || answer.release?.worktree || ''
const listed = (items) => (items?.length ? items.join(', ') : 'none')

// Roles whose empty answer is retried once with a fresh agent: a reviewer may have posted before it died, and the fresh one replaces
// that section; the others leave nothing behind. A
// build agent that returns nothing escalates at once (its work needs the lead's look).
const RETRIED = ['reviewer', 'judgement']
// relies on CC-32: step agents have a plugin type whose only tool is the shell, so they start
// with less context. A call with it that fails or returns nothing is retried once as a general
// agent, so a Claude Code that doesn't honour the type slows a run but never stops it.
const STEP_AGENT = 'gc-factory:step'

async function ask(st, role, prompt, opts) {
  log(`task ${st.task}: ${role}`)
  st.calls++
  let why = 'returned nothing (skipped, or the agent died)'
  try {
    const answer = await agent(prompt, { label: `${role} · task ${st.task}${st.reviewMd ? ' (REVIEW.md)' : ''}`, ...opts })
    if (answer !== null && answer !== undefined) return { answer }
  } catch (err) {
    why = `failed: ${err?.message ?? err}`
  }
  return { why }
}

async function call(st, role, prompt, opts) {
  const first = await ask(st, role, prompt, opts)
  if ('answer' in first) return first.answer
  const { agentType, ...general } = opts
  const typedStep = agentType === STEP_AGENT
  if (!typedStep && !RETRIED.includes(role)) stop('escalated', `the ${role} ${first.why}; nothing was retried`)
  const second = await ask(st, role, prompt, typedStep ? general : opts)
  if (!('answer' in second)) stop('escalated', `the ${role} returned nothing twice (${first.why}; then ${second.why})`)
  const retried = typedStep ? 'the step agent type failed; ran as a general agent' : `retried the ${role} once`
  out.friction.push(`task ${st.task}: ${retried}: ${first.why}`)
  return second.answer
}

async function step(st, role, words, settling = [], note = '') {
  // relies on CC-20: a workflow agent runs `gc-factory` with no prompt
  // relies on CC-34: a foreground command may run for 10 minutes, longer than a step waits
  const command = ['gc-factory workflow step', ...words].join(' ')
  const prompt = `Run \`${command}\` in the foreground, with the Bash tool's \`timeout\` at 600000, and return the JSON object it prints, unchanged.${note}`
  const answer = await call(st, role, prompt, { phase: 'Steps', agentType: STEP_AGENT, model: 'haiku', effort: 'low', schema: STEP })
  for (const path of settling) st.settled.add(path)
  for (const s of answer.settled) {
    if (s.state === 'removed' || s.state === 'missing') continue
    const saved = s.leftover ? `, its work saved as commit ${s.leftover}` : ''
    out.notes.push(`task ${st.task}: worktree ${s.worktree} was ${s.state}${saved}${s.note ? ` (${s.note})` : ''}`)
  }
  return answer
}

// The delivery is a process of its own (decision record 0083): while it runs, or once after an
// answer with no result, another step agent asks for its result.
async function deliverPr(st, words, paths) {
  let d = (await step(st, 'delivery step', words, paths)).deliver
  let asked = false // the last answer was unusable, and this one is the repeat
  for (let waits = 0; ; waits++) {
    const unusable = !d || (!d.waiting && d.ran && d.outcome === null)
    if (!unusable && !d.waiting) return d
    if (unusable && asked) stop('escalated', 'the delivery step gave no delivery result')
    if (waits === MAX_WAITS) stop('escalated', `PR #${st.pr}'s delivery had not ended after ${MAX_WAITS} waits${d ? `: ${d.lastLine}` : ''}`)
    asked = unusable
    // counted over the item, so that no two prompts are the same if a run is resumed
    const note = ` This is wait ${++st.waits} for this delivery's result.`
    d = (await step(st, 'delivery step', ['--deliver', String(st.pr), '--wait'], [], note)).deliver
  }
}

function addWorktree(st, answer) {
  const path = worktreeOf(answer)
  if (path && !/[`\n]/.test(path) && !st.worktrees.includes(path)) st.worktrees.push(path)
}

// The item's one usage reading. A carried item takes it first of all, in a step agent that also
// frees its branch from any worktree still holding it; a fresh item's first build agent takes
// it as its first command (see `build`). Either way `applyUsage` follows the same rules.
async function start(st) {
  st.started = true
  if (paused) stop(st.calls || st.pr ? 'open' : 'notStarted', paused)
  const before = st.calls || st.pr
  const seq = ++readings
  const { usage } = await step(st, 'usage step', ['--usage', '--free', st.carried])
  applyUsage(st, usage, before, seq)
}

// Agents answer out of order: a reading's limit applies only if it started after the last applied.
function applyUsage(st, usage, before, seq) {
  if (!usage) {
    out.friction.push(`task ${st.task}: ${st.carried ? 'the usage step' : 'the first build agent'} gave no reading; the limit stayed ${limit}`)
    return
  }
  if (usage.unavailable && !unavailableNoted) {
    unavailableNoted = true
    out.friction.push(`usage unavailable, so pacing ran at its fallback (parallel ${usage.parallel}): ${usage.line}`)
  }
  if (usage.pause || usage.parallel < 1) {
    if (!paused) out.friction.push(`usage pause before task ${st.task}: ${usage.line}`)
    paused = paused ?? usage.line
    stop(before ? 'open' : 'notStarted', paused)
  }
  if (seq > appliedReading) {
    appliedReading = seq
    limit = Math.min(args.parallel, usage.parallel)
  }
  wake()
}

const USAGE_FIRST =
  'Run `gc-factory workflow step --usage` first and put its `usage` object in your answer\'s `usage`. If `pause` is true or `parallel` is under 1, answer `status: "paused"` with that reading and do nothing else.'

async function build(st, role, prompt) {
  if (!st.slot) {
    await takeSlot(false)
    st.slot = true
  }
  const fresh = !st.started && !st.carried
  let seq = 0
  if (fresh) {
    st.started = true
    if (paused) stop(st.calls ? 'open' : 'notStarted', paused)
    prompt = `${USAGE_FIRST} ${prompt}`
    seq = ++readings
  } else if (!st.started) {
    await start(st)
    if (building > limit) {
      // a lower limit holds new starts, this one included, until fewer are building
      giveSlot(st)
      await takeSlot(true)
      st.slot = true
    }
  }
  const opts = { phase: 'Build', agentType: `gc-factory:${role}`, isolation: 'worktree', schema: role === 'worker' ? WORKER : TEST_AUTHOR }
  if (st.risk === 'high') opts.model = 'opus'
  const before = st.calls
  const first = await call(st, role, `${prompt} ${RELEASE_STEP}`, opts)
  addWorktree(st, first)
  if (fresh) {
    // a lower limit doesn't stop this agent: it holds the later starts
    applyUsage(st, first.usage, before, seq)
    if (first.status === 'paused') stop('escalated', `the ${role} answered paused without a reading that says to pause`)
  }
  if (first.release?.clean === true) return first
  let left = first.release
  if (!left) {
    // no release: settle the tree from outside, which saves what is left and frees the branch
    const path = worktreeOf(first)
    if (!st.worktrees.includes(path)) stop('escalated', `the ${role} gave no release and no usable worktree`)
    left = (await step(st, 'settle step', ['--settle', quote(path)], [path])).settled[0]
    if (!left || left.state === 'removed' || left.state === 'missing') return first
  }
  if (!left.leftover) stop('escalated', `the ${role} left work in ${worktreeOf(first)}, and none of it was saved as a commit`)
  out.friction.push(`task ${st.task}: the ${role} left work in its worktree and was started again`)
  const restart = [
    `Files left: ${listed(left.files)}. Unpushed commits: ${listed(left.unpushed)}.`,
    `The previous agent left this work in its worktree, saved as commit \`${left.leftover}\`.`,
    `Check out the branch as your brief says, bring over what belongs to the task from that commit (\`git diff ${left.head || `${left.leftover}^`} ${left.leftover}\`, \`git checkout ${left.leftover} -- <path>\`, \`git cherry-pick\` for an unpushed commit), commit and push it, and leave scratch out.`,
  ].join(' ')
  const again = await call(st, role, `${prompt.replace(`${USAGE_FIRST} `, '')} ${restart} ${RELEASE_STEP}`, opts)
  addWorktree(st, again)
  if (again.release?.clean !== true) {
    stop('escalated', `the ${role} left work in its worktree twice: ${worktreeOf(first)} and ${worktreeOf(again)}`)
  }
  return again
}

function workerPrompt(st, instructions) {
  const parts = [`Task ${st.task}.`]
  if (st.pr) parts.push(`Rework PR #${st.pr}${st.branch ? `, branch ${st.branch}` : ''}.`)
  else if (st.branch) parts.push(`The test author's failing tests are on branch ${st.branch}.`)
  parts.push(CONSUMING)
  if (instructions) parts.push(`Changes to make: ${instructions}`)
  parts.push('Answer `pr-opened` with the PR number once the PR is open and pushed.')
  return parts.join(' ')
}

async function judge(st, stage, answer) {
  giveSlot(st)
  if (++st.judgements > MAX_JUDGEMENTS) stop('escalated', `${MAX_JUDGEMENTS} judgement calls didn't settle it; it stopped at ${stage}`)
  const prompt = [
    `Judgement call for the batch workflow: task ${st.task}, PR ${st.pr ? `#${st.pr}` : 'none yet'}, stage \`${stage}\`, ${st.reviews} review(s) in this run.`,
    answer ? `The answer that needs judgement: ${JSON.stringify(answer)}` : 'It was carried in from an earlier run: read the PR.',
    'Start no agent: the workflow starts the next one from your answer. Choose one `action`: `rework` (a fresh worker gets your `instructions`, then the first review; after a review, the same as `second-review`); `second-review` (a fresh worker gets your `instructions`, then a fresh reviewer); `review` (a fresh reviewer for the PR as it stands, with no worker); `deliver` or `accept` (the delivery step, as the PR stands); `mark-ready` (the delivery step with `--mark-ready`, for a settled Tier C PR); `escalate` or `park` (the PR becomes the lead\'s, with `reason` as its question). After two reviews, an action that leads to a third is escalated.',
    "Don't check out a branch or edit files in this checkout.",
  ].join('\n')
  const j = await call(st, 'judgement', prompt, { phase: 'Judgement', agentType: 'gc-factory:delivery-manager', schema: JUDGEMENT })
  if (j.action === 'escalate' || j.action === 'park') stop('escalated', j.reason || `${j.action} at ${stage}`)
  if (st.secondFailed && j.action !== 'accept' && j.action !== 'deliver') {
    stop('escalated', `the second review wasn't clean, and a third review is the lead's (judged ${j.action}: ${j.reason})`)
  }
  if (REVIEWED.includes(j.action) && st.reviews >= 2) stop('escalated', `a third review is the lead's (judged ${j.action}: ${j.reason})`)
  if (j.action === 'review' && !st.pr) stop('escalated', `there is no PR to review (judged review: ${j.reason})`)
  return j
}

async function runItem(item, reviewMdItem = false) {
  const from = item.from ? FROM[item.from] : null
  const st = { task: item.task, risk: item.risk, pr: item.pr ?? null, branch: item.branch ?? null, reviewMd: reviewMdItem }
  Object.assign(st, { carried: st.branch, secondFailed: false, judgements: 0, calls: 0, waits: 0, slot: false, started: false })
  Object.assign(st, { worktrees: [], settled: new Set() })
  st.reviews = from === 'judge' || from === 'deliver' ? 1 : 0 // a carried PR at those stages was reviewed
  let stage = from ?? (item.testFirst ? 'test-author' : 'worker')
  let pending = { stage: item.from, answer: null } // what the next judgement call is given
  let instructions = ''
  let markReady = false
  let notReady = null // the stage the last delivery step found the PR at, until new work
  let end
  try {
    if (st.carried && stage !== 'test-author' && stage !== 'worker') await start(st)
    for (;;) {
      if (stage === 'test-author') {
        const a = await build(st, 'test-author', `Task ${st.task}. ${CONSUMING} Answer \`committed\` with the branch and commit, \`not-needed\`, or \`blocked\` with the reason in \`note\`.`)
        if (a.status === 'blocked') {
          pending = { stage: 'test author blocked', answer: a }
          stage = 'judge'
        } else {
          if (a.status === 'committed' && !a.branch) stop('escalated', 'the test author answered committed with no branch')
          st.branch = a.status === 'committed' ? a.branch : null
          stage = 'worker'
        }
      } else if (stage === 'worker') {
        const w = await build(st, 'worker', workerPrompt(st, instructions))
        giveSlot(st)
        out.friction.push(...w.friction.map((f) => `task ${st.task}: ${f}`))
        if (w.status !== 'pr-opened') {
          stop('escalated', `the worker answered ${w.status}${w.note ? `: ${w.note}` : ''}${w.status === 'oversized' ? ' (a split is the lead\'s)' : ''}`)
        }
        st.pr = st.pr ?? w.pr
        if (!isNumber(st.pr)) stop('escalated', 'the worker answered pr-opened with no PR number')
        if (w.branch) st.branch = w.branch
        instructions = ''
        notReady = null
        stage = 'review' // always: no rework reaches delivery unreviewed (the method, §8 step 6)
      } else if (stage === 'review') {
        const second = st.reviews >= 1
        const prompt = `${second ? 'Second review. ' : ''}Review PR #${st.pr} for task ${st.task}. ${CONSUMING} \`reviewMdLines\` holds only a proposed new \`docs/REVIEW.md\` line, written as a pattern to check with the PR that showed it, for a kind of defect this review found that no existing line covers; otherwise leave \`reviewMdLines\` empty. Findings, notes and your check of the existing lines go in the other fields.`
        const r = await call(st, 'reviewer', prompt, { phase: 'Review', agentType: 'gc-factory:reviewer', isolation: 'worktree', model: 'opus', schema: REVIEWER })
        addWorktree(st, r)
        st.reviews++
        out.notes.push(...r.notes.map((n) => `task ${st.task}, PR #${st.pr}: ${n}`))
        if (!st.reviewMd) for (const line of r.reviewMdLines) if (line.trim() && !reviewMd.includes(line)) reviewMd.push(line)
        if (r.verdict === 'clean' && !r.defects.length && !r.needsHuman.length) {
          stage = 'deliver'
          continue
        }
        if (second) st.secondFailed = true
        out.friction.push(`task ${st.task}: review ${st.reviews} answered ${r.verdict} (${r.defects.length} defects, ${r.needsHuman.length} for the human)`)
        pending = { stage: second ? 'second review' : 'review', answer: r }
        stage = 'judge'
      } else if (stage === 'judge') {
        const j = await judge(st, pending.stage, pending.answer)
        if (j.action === 'rework' || j.action === 'second-review') {
          instructions = j.instructions
          stage = 'worker'
        } else if (j.action === 'review') {
          stage = 'review'
        } else {
          markReady = j.action === 'mark-ready'
          stage = 'deliver'
        }
      } else {
        if (!st.pr) stop('escalated', 'there is no PR to deliver')
        const paths = st.worktrees.filter((p) => !st.settled.has(p))
        const words = [...paths.flatMap((p) => ['--settle', quote(p)]), '--deliver', String(st.pr)]
        if (markReady) words.push('--mark-ready')
        markReady = false
        const d = await deliverPr(st, words, paths)
        out.confirmLater.push(...d.confirmLater.map((e) => `PR #${st.pr}: ${e}`))
        if (d.ran && (d.outcome === 'merged' || d.outcome === 'ready')) {
          const tier = /\(Tier ([ABC])\)/.exec(d.lastLine)?.[1] ?? null
          end = d.outcome === 'merged' ? ['merged', { task: st.task, pr: st.pr, tier }] : ['ready', { task: st.task, pr: st.pr }]
          break
        }
        // the same stage again with no new work: another judgement call would only repeat itself
        if (!d.ran && d.stage === notReady) stop('escalated', `PR #${st.pr} is still at ${d.stage} after the judgement call: ${d.lastLine}`)
        notReady = d.ran ? null : d.stage
        // a delivery can stop before it runs, as when `gc-factory` refuses to merge from a checkout
        pending = { stage: d.ran || d.outcome === 'stopped' ? `stopped: ${d.lastLine}` : d.stage, answer: d }
        stage = 'judge'
      }
    }
  } catch (err) {
    const why = err?.stop ? err : { stop: 'escalated', text: `the workflow failed at ${stage}: ${err?.message ?? err}` }
    if (why.stop === 'notStarted') end = ['notStarted', { task: st.task, reason: why.text }]
    else if (why.stop === 'open') end = ['open', { task: st.task, pr: st.pr, stage: `${stage}, held by a usage pause: ${why.text}` }]
    else end = ['escalated', { task: st.task, pr: st.pr, question: why.text }]
  } finally {
    giveSlot(st)
  }
  out[end[0]].push(end[1])
  log(`task ${st.task}: ${end[0]}`)
}

// The method's §7.4 rule: new docs/REVIEW.md lines from the batch's reviews become a task of
// this batch, taken through a worker, a reviewer and delivery.
async function fileReviewMdLines() {
  const lines = reviewMd.map((line) => `- ${line.replace(/^-\s*/, '')}`).join('\n')
  const prompt = `Judgement call for the batch workflow, before its report: the batch's reviews named new kinds of defect for \`docs/REVIEW.md\`. Open a task issue for these lines, part of this batch, and answer \`accept\` with the new task's number as \`#<n>\` in \`instructions\`, or \`escalate\` with the reason. When no line is a new kind of defect (each repeats a line already in \`docs/REVIEW.md\`, or is a finding, a note or a check rather than a pattern), open nothing and answer \`accept\` with no task number, giving the reason in \`reason\`. Start no agent.\n${lines}`
  const opts = { label: 'judgement · REVIEW.md lines', phase: 'Judgement', agentType: 'gc-factory:delivery-manager', schema: JUDGEMENT }
  const j = await Promise.resolve()
    .then(() => agent(prompt, opts))
    .catch(() => null)
  const task = Number(/#(\d+)/.exec(j?.instructions ?? '')?.[1])
  if (j && j.action === 'accept' && !isNumber(task)) {
    out.notes.push(`REVIEW.md lines: no task opened: ${j.reason}\n${lines}`)
    return
  }
  if (!j || j.action === 'escalate' || j.action === 'park' || !isNumber(task)) {
    out.escalated.push({ task: null, pr: null, question: `No task was opened for the REVIEW.md lines (${j ? j.reason : 'the judgement call returned nothing'}):\n${lines}` })
    return
  }
  await runItem({ task, testFirst: false, risk: 'normal' }, true)
}

await pipeline(args.tasks, (item) => runItem(item))
if (reviewMd.length) await fileReviewMdLines()
log(`batch done: ${out.merged.length} merged, ${out.ready.length} ready, ${out.escalated.length} escalated, ${out.open.length} open, ${out.notStarted.length} not started`)
// relies on CC-17: the result reaches the lead as the workflow's end notification
return out
