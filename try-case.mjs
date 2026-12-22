// Typed prices are integer cents. The quote scenarios never reserve capacity.
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {approvalReview, fromQuotes} from './src/deal-desk.mjs'

const csv = readFileSync(new URL('examples/approvals.csv',import.meta.url),'utf8')
const price = (text,now) => approvalReview(fromQuotes(text,now))
const current = price(csv,7)
assert.equal(current.state,'REVIEW')
assert.deepEqual(current.single.map(x=>x.cost_minor),[0,0])
assert.equal(current.joint_cost_minor,79000)
assert.equal(current.flexible_minor - current.keeping_all_minor,79000)
assert.equal(current.minimum_releases,1)
assert.deepEqual(current.releases.map(x=>x.release[0]),['RM','XT'])
assert.deepEqual(current.displaced_jobs,['Inbound'])

// Re-price the book with the renewal contractually locked. Only XT can move.
const locked = price(csv.replace('125000,1,1,1,0,','125000,1,1,1,1,'),7)
assert.deepEqual(locked.releases.map(x=>x.release),[['XT']])
const expired = price(csv,10)
assert.equal(expired.state,'HOLD')
assert.equal(expired.joint_cost_minor,null)
assert.equal(expired.review_before,null)
assert.equal(expired.minimum_releases,null)
assert.deepEqual(expired.releases,[])
// A locked Monday job with no remaining Monday capacity cannot be reassigned.
const unavailable = csv.replace('125000,1,1,1,0,','125000,0,1,1,1,')
  .replace('NM,Inbound,Mon,89000,1,','NM,Inbound,Mon,89000,0,')
const conflict = price(unavailable,7)
assert.deepEqual(conflict.deficits,['Mon'])
for (const stop of [expired,conflict]) {
  assert.equal(stop.state,'HOLD')
  for (const key of ['joint_cost_minor','keeping_all_minor','flexible_minor','minimum_releases'])
    assert.equal(stop[key],null)
  for (const key of ['selected','single','displaced_jobs','releases']) assert.deepEqual(stop[key],[])
}
// A separate fictional edition with fresh prices. The clock never goes backwards.
const renewal = csv.replaceAll('Quote5,onboard,Desk,10','Quote6,onboard,Desk,16')
const renewed = price(renewal,10)
assert.equal(renewed.state,'REVIEW')
assert.equal(renewed.review_before,16)
assert.equal(renewed.joint_cost_minor,79000)
for (const row of [current,locked,expired,conflict,renewed]) {
  assert.equal(row.authority,'none')
  assert.equal(row.external_actions,0)
}
const facts = {
  unit:'USD cents', flexible:current.flexible_minor, both:current.keeping_all_minor,
  foregone:current.joint_cost_minor, individual:current.single.map(x=>x.cost_minor),
  choices:current.releases, lockedRenewal:locked.releases[0].release[0],
  expired:expired.state, refreshed:renewed.state, effectCount:0
}
console.log(process.argv.includes('--json') ? JSON.stringify(facts) : [
  'Either approval alone costs $0. Keeping both displaces Inbound.',
  '$3,025 flexible minus $2,235 committed leaves $790 in play.',
  'Ask about RM or XT. If Renewal is locked, only XT can move.',
  'Tick 10 · old quote held, no price. New quote through tick 15 · review.',
  'No booking or approval changed.'
].join('\n'))
