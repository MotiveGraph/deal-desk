/** Quantify what keeping every prior flexible commitment costs. No changes are applied. */
import {isDeepStrictEqual} from 'node:util'
import {approvalCost} from './approval-cost.mjs'

const fields = 'id,job,pool,minor,capacity,eligible,prior,locked,terms,duty,issuer,until'

function requireValue(test, why) {
  if (!test) throw new TypeError(why)
}

// This narrow table contains only integer cells, flags and opaque codes. Use the
// book contract for old terms that differ from today's offer or a custom route.
export function fromQuotes(text, now) {
  requireValue(typeof text === 'string' && text.length <= 65536, 'TABLE_SIZE')
  const lines = text.replace(/^\uFEFF/, '').replace(/\r\n/g, '\n').replace(/\n$/, '').split('\n')
  requireValue(lines.shift() === fields && lines.length > 0 && lines.length <= 18, 'HEADER_OR_ROW_LIMIT')
  const book = {
    schema: 'option-book/1', unit: 'USD-cent',
    bound: {requests:6, choices:3, pools:4, leaves:4096}, now,
    jobs: [], pools: {}, edges: [], prior: [], locked: [], proofs: []
  }
  for (const [index, line] of lines.entries()) {
    const cells = line.split(',')
    const why = 'ROW_' + (index + 2)
    requireValue(cells.length === 12 && cells.every(cell => /^[A-Za-z0-9_-]{1,48}$/.test(cell)), why)
    const [id, job, pool, minor, capacity, eligible, prior, locked, terms, duty, issuer, until] = cells
    requireValue([capacity, eligible, prior, locked].every(x => x === '0' || x === '1')
      && [minor, until].every(x => /^(0|[1-9][0-9]{0,9})$/.test(x))
      && !Object.hasOwn(Object.prototype, pool) && pool !== 'prototype', why)
    if (!book.jobs.includes(job)) book.jobs.push(job)
    requireValue(!Object.hasOwn(book.pools, pool) || book.pools[pool] === Number(capacity), 'CAPACITY_' + why)
    book.pools[pool] = Number(capacity)
    const edge = {id,job,pool,minor:Number(minor),route:[job,pool],terms,duty,issuer,proof:id,until:Number(until)}
    book.edges.push(edge)
    book.proofs.push({id, eligible:eligible === '1'})
    if (prior === '1') book.prior.push({...edge,route:[job,pool]})
    if (locked === '1') book.locked.push(id)
  }
  return book
}

export function approvalReview(book) {
  const result = approvalCost(book)
  const output = {schema:'deal-desk/1', authority:'none', external_actions:0, unit:result.unit,
    state:result.hold || result.deficits.length ? 'HOLD' : 'REVIEW',
    as_of:book.now, review_before:book.edges.filter(e=>e.until>book.now)
      .reduce((tick,e)=>Math.min(tick,e.until),Number.MAX_SAFE_INTEGER),
    locked:result.locked, deficits:result.deficits, flexible_minor:result.flexible_minor}
  if (output.review_before === Number.MAX_SAFE_INTEGER) output.review_before = null
  // Consumers may display any populated number. Keep failed comparisons diagnostic only.
  const stop = details => ({...output,...details,state:'HOLD', flexible_minor:null,
    keeping_all_minor:null, joint_cost_minor:null, minimum_releases:null, alternative_optima:null,
    selected:[], single:[], displaced_jobs:[], releases:[]})
  if (result.hold) return stop({reason:result.reason, next:'Resolve the hold before pricing the book.'})
  const edges = new Map(book.edges.map(edge => [edge.id,edge]))
  const requests = result.keep.at(-1)
  const required = requests?.required ?? []
  const prior = book.prior.filter(p => required.includes(p.id))
  const all = requests?.choice
  const jobs = ids => new Set(ids.map(k => edges.get(k).job))
  const chosen = jobs(result.selected)
  // Every value-optimal selection is in ties. Releases must also include
  // revised footprints even when the same option ID happens to win again.
  let count = Infinity
  const ways = new Map()
  for (const tie of result.tied_assignments) {
    const ids = tie.map(x => x.id)
    const release = prior.filter(p => !ids.includes(p.id) || !isDeepStrictEqual(p,edges.get(p.id)))
      .map(x => x.id).sort()
    if (release.length < count) {
      ways.clear()
      count = release.length
    }
    if (release.length === count && !ways.has(release.join(','))) {
      ways.set(release.join(','), {release, selection:ids})
    }
  }
  const lockedIssues = book.locked.filter(id => {
    const term = edges.get(id)
    return term.until <= book.now || !book.proofs.find(p => p.id === term.proof)?.eligible
  })
  const blocked = lockedIssues.length > 0 || result.deficits.length > 0
  if (blocked || (requests && !all)) return stop({locked_evidence_due:lockedIssues,
    required, unavailable:requests?.unavailable ?? null, next:blocked
      ? 'Resolve the binding commitments before considering any reassignment.'
      : 'Renew changed or unavailable approvals. No joint cost is available.'})
  return {...output, state:'REVIEW',
    locked_evidence_due:lockedIssues, selected:result.selected,
    single:result.keep.filter(x => x.required.length === 1)
      .map(x => ({id:x.required[0], cost_minor:x.cost_minor, unavailable:x.unavailable})),
    required, keeping_all_minor:all?.minor ?? (requests ? null : result.flexible_minor),
    joint_cost_minor:requests ? result.joint_cost_minor : 0,
    unavailable:requests?.unavailable ?? null,
    displaced_jobs:all ? [...chosen].filter(job => !jobs(all.selection).has(job)) : [],
    minimum_releases:count, releases:[...ways.values()], alternative_optima:result.tied_assignments.length,
    next:'Review the displaced work and the minimum releases with the approval owner.'}
}
