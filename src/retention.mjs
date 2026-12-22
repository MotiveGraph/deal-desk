/** Read-only, one fixed design. No conversion to the whole-dollar revision engine. */
import {isDeepStrictEqual as equal} from 'node:util'

const domain = Object.freeze({requests:6,choices:3,pools:4,leaves:4096})
const code = x=>typeof x==='string' && /^[A-Za-z0-9_-]{1,48}$/.test(x) &&
  !Object.hasOwn(Object.prototype,x) && x!=='prototype'
const natural = x=>Number.isSafeInteger(x) && !Object.is(x,-0) && x>=0 && x<=1000000000
const unique = xs=>new Set(xs).size===xs.length
const requireThat = (test,name)=>{ if(!test) throw TypeError(name) }
function exact(o,keys){
  const names=keys.split(' ')
  requireThat(o && Object.getPrototypeOf(o)===Object.prototype && Object.keys(o).length===names.length &&
    names.every(k=>Object.hasOwn(o,k)),'FIELDS')
}
function sequence(xs,maximum){
  requireThat(Array.isArray(xs) && xs.length<=maximum && Object.keys(xs).length===xs.length,'SIZE')
}
const cmp=(a,b)=>a<b?-1:a>b?1:0
function lexical(a,b){
  for(let i=0;i<Math.min(a.length,b.length);i++)if(a[i]!==b[i])return cmp(a[i],b[i])
  return a.length-b.length
}

function read(b){
  exact(b,'schema unit bound now jobs pools edges prior locked proofs')
  requireThat(b.schema==='option-book/1' && b.unit==='USD-cent','UNIT')
  requireThat(equal(b.bound,domain),'BOUND')
  requireThat(natural(b.now),'TICK')
  sequence(b.jobs,6)
  requireThat(b.jobs.length>0 && b.jobs.every(code) && unique(b.jobs),'JOBS')
  requireThat(b.pools && Object.getPrototypeOf(b.pools)===Object.prototype,'POOLS')
  const pools=Object.keys(b.pools)
  requireThat(pools.length>0 && pools.length<=4 && pools.every(p=>code(p)&&
    natural(b.pools[p]) && b.pools[p]<=1),'POOLS')
  sequence(b.edges,18)
  sequence(b.prior,6)
  sequence(b.locked,4)
  sequence(b.proofs,36)
  for(const e of [...b.edges,...b.prior]){
    exact(e,'id job pool minor route terms duty proof issuer until')
    sequence(e.route,12)
    requireThat([e.id,e.terms,e.duty,e.proof,e.issuer,...e.route].every(code) &&
      e.route.length && b.jobs.includes(e.job) && pools.includes(e.pool) &&
      natural(e.until) && natural(e.minor),'FOOTPRINT')
  }
  for(const field of ['job','pool','id'])
    requireThat(unique(b.prior.map(e=>e[field])),'PRIOR')
  const byId=new Map(b.edges.map(e=>[e.id,e]))
  requireThat(byId.size===b.edges.length && unique(b.locked) && b.locked.every(k=>byId.has(k)),'OPTION')
  const fixed=b.locked.map(k=>byId.get(k))
  requireThat(unique(fixed.map(e=>e.job)) && unique(fixed.map(e=>e.pool)),'LOCKS')
  const claims=new Map()
  let conflict=false
  for(const proof of b.proofs){
    exact(proof,'id eligible')
    requireThat(code(proof.id) && typeof proof.eligible==='boolean','PROOF')
    if(claims.has(proof.id) && claims.get(proof.id)!==proof.eligible)conflict=true
    claims.set(proof.id,proof.eligible)
  }
  requireThat(b.edges.every(e=>claims.has(e.proof)),'MISSING_PROOF')
  let leaves=1
  for(const job of b.jobs){
    const alternatives=b.edges.filter(e=>e.job===job).length
    requireThat(alternatives<=domain.choices,'FANOUT')
    leaves*=alternatives+1
  }
  requireThat(leaves<=domain.leaves,'BOUND')
  return {byId,fixed,claims,conflict,leaves}
}

export function retention(b){
  const {byId,fixed,claims,conflict,leaves}=read(b)
  const inactive = new Set(fixed.map(e=>e.job))
  const taken = new Set(fixed.map(e=>e.pool))
  const scope={schema:'retention/1',unit:b.unit,authority:'none',locked:[...b.locked].sort(),
    deficits:[...taken].filter(k=>b.pools[k]===0).sort()}
  if(conflict)return {...scope,hold:true,reason:'CONFLICTING_PROOF'}
  const jobs=b.jobs.filter(k=>!inactive.has(k))
  const prior=b.prior.filter(e=>!inactive.has(e.job))
  const priorJobs=new Map(prior.map(e=>[e.job,e]))
  const usable=b.edges.filter(e=>claims.get(e.proof) && e.until>b.now && b.pools[e.pool]===1 &&
    !taken.has(e.pool) && !inactive.has(e.job))
  const current=prior.filter(e=>usable.includes(byId.get(e.id)) && equal(e,byId.get(e.id))).map(e=>e.id)
  // Assign pools rather than rows. A decline branch also exists for each unused pool.
  const windows=Object.keys(b.pools).filter(k=>!taken.has(k) && b.pools[k])
  const legal=[]
  const picks=new Map()
  function enumerate(i,value){
    if(i===windows.length){
      const ids=[...picks.values()].sort()
      const retained=ids.filter(id=>current.includes(id))
      const changes=jobs.filter(j=>picks.get(j)!==priorJobs.get(j)?.id).length
      legal.push({value,ids,retained,changes})
      return
    }
    enumerate(i+1,value)
    for(const e of usable){
      if(e.pool!==windows[i] || picks.has(e.job))continue
      picks.set(e.job,e.id)
      enumerate(i+1,value+e.minor)
      picks.delete(e.job)
    }
  }
  enumerate(0,0)
  requireThat(legal.length<=leaves,'ENUMERATION')
  legal.sort((x,y)=>y.value-x.value || y.retained.length-x.retained.length ||
    x.changes-y.changes || lexical(x.ids,y.ids))
  const winner=legal[0],conditions={},witnesses={}
  const wanted=prior.map(e=>e.id).sort()
  const point=r=>r?{minor:r.value,selection:r.ids}:null
  for(const group of [...wanted.map(k=>[k]),wanted]){
    if(!group.length)continue
    const keep=legal.find(p=>group.every(id=>p.retained.includes(id)))
    const exclude=legal.find(p=>group.every(id=>!p.ids.includes(id)))
    const drop=legal.find(p=>group.every(id=>!p.retained.includes(id)))
    const key=group.join(',')
    conditions[key]={keep:keep?.value??null,exclude:exclude.value,invalidate:winner.value}
    witnesses[key]={keep:point(keep),exclude:point(exclude),dropExact:point(drop),
      loss:keep?winner.value-keep.value:null,unavailable:keep?null:'NO_JOINT_CURRENT_FOOTPRINT'}
  }
  return {...scope,hold:false,value:winner.value,selected:winner.ids,retained:winner.retained,
    changes:winner.changes,conditions,witnesses,legalSets:legal.length,
    ties:legal.filter(row=>row.value===winner.value).map(row=>row.ids).sort(lexical),
    assignment:winner.ids.map(k=>({...byId.get(k),route:[...byId.get(k).route]})),
    incident:scope.deficits.length?'LOCKED_SHORTAGE':null}
}

export function verifyRetention(input,receipt){
  requireThat(equal(retention(input),receipt),'RETENTION_MISMATCH')
  return true
}

export function chain(locked=false){
  requireThat(typeof locked==='boolean','LOCKS')
  const edges=[['a1','a','s1',100000],['a2','a','s3',95000],['b1','b','s2',100000],
    ['b2','b','s3',95000],['c1','c','s1',80000],['c2','c','s2',80000]].map(([id,job,pool,minor])=>
    ({id,job,pool,minor,route:[job,pool],terms:'t1',duty:'install',proof:id,issuer:'desk',until:12}))
  return {schema:'option-book/1',unit:'USD-cent',bound:{...domain},now:6,jobs:['a','b','c'],
    pools:{s1:1,s2:1,s3:1},edges,prior:structuredClone([edges[0],edges[2]]),locked:locked?['a1','b1']:[],
    proofs:edges.map(e=>({id:e.id,eligible:true}))}
}
