import {test} from 'node:test'
import assert from 'node:assert/strict'
import {chain,retention,verifyRetention} from '../src/retention.mjs'

test('two individual approvals can collide',()=>{
  const b=chain(),r=retention(b)
  assert.deepEqual(r.ties,[['a1','b2','c2'],['a2','b1','c1']])
  assert.equal(r.value,275000)
  assert.deepEqual(r.retained,['a1'])
  assert.equal(r.witnesses['a1,b1'].loss,75000)
  assert.equal(retention(chain(true)).value,0)
  b.edges.reverse()
  assert.equal(verifyRetention(b,r),true)
})
test('counterfactuals distinguish the exact review from the economic proposal',()=>{
  for (const mutate of [e=>e.route.reverse(),e=>e.minor++,e=>e.terms='r2',e=>e.issuer='other',
    e=>e.duty='certify',e=>e.until++,e=>e.proof='a2']){
    const b=chain()
    mutate(b.edges[0])
    const r=retention(b)
    assert.equal(r.conditions.a1.keep,null)
    assert.equal(r.witnesses.a1.dropExact.minor,r.value)
    assert.equal(r.retained.includes('a1'),false)
  }
  const b=chain()
  b.edges[0].minor=b.prior[0].minor=145001
  const p=retention(b)
  assert.equal(p.conditions.a1.exclude,275000)
  assert.equal(p.conditions.a1.invalidate,320001)
  b.edges.push({...b.edges[2],id:'z',minor:200000})
  assert.ok(retention(b).value>p.value)
})
test('no unit, bound, or witness substitution',()=>{
  for (const edit of [b=>delete b.bound,b=>b.bound.leaves=1,b=>b.unit='USD',b=>b.edges[0].minor=1.25,
      b=>b.prior[0].minor=true,b=>b.locked=['a1','a2'],b=>b.proofs.pop(),b=>b.pools.s1=2]){
    const b=chain();edit(b);assert.throws(()=>retention(b))
  }
  for(const edit of [r=>r.value++,r=>r.ties.pop(),r=>r.witnesses.a1.keep.minor++,r=>r.assignment.pop()]){
    const b=chain(),r=retention(b);edit(r)
    assert.throws(()=>verifyRetention(b,r))
  }
  const b=chain(true);b.pools.s1=0
  assert.deepEqual(retention(b).deficits,['s1'])
})
