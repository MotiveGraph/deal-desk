/** Owner comparison. Keep binding decisions separate from flexible proposals. */
import {retention, verifyRetention} from './retention.mjs'

export function approvalCost(book) {
  const r = retention(book)
  verifyRetention(book, r)
  const base = {schema: 'approval-cost/1', unit: r.unit, authority: 'none',
    locked: r.locked, deficits: r.deficits, hold: r.hold}
  if (r.hold) return {...base, reason: r.reason, flexible_minor: null, keep: null}
  const terms = new Map(book.edges.map(e => [e.id, e]))
  const rows = ids => ids.map(id => {
    const {job, pool, minor} = terms.get(id)
    return {id, job, pool, minor}
  })
  const keep = Object.entries(r.witnesses).sort(([a], [b]) =>
    a.split(',').length - b.split(',').length || (a < b ? -1 : a > b ? 1 : 0)).map(([key, w]) => ({
    required: key.split(','), choice: w.keep, cost_minor: w.loss, unavailable: w.unavailable,
    exclude_ids: w.exclude, drop_exact: w.dropExact,
    without_review_minor: r.conditions[key].invalidate,
    enters: w.keep && w.keep.selection.filter(k => !r.selected.includes(k)),
    leaves: w.keep && r.selected.filter(k => !w.keep.selection.includes(k))
  }))
  return {...base, flexible_minor: r.value, selected: r.selected, retained: r.retained,
    fresh_review: r.selected.filter(k => !r.retained.includes(k)),
    legal_sets: r.legalSets, tied_assignments: r.ties.map(rows), keep,
    joint_cost_minor: keep.length ? keep.at(-1).cost_minor : null,
    incident: r.incident}
}
