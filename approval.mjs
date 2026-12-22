#!/usr/bin/env node
/** Work from a private option book, an array of books or a small CSV quote table. */
import {readFileSync, statSync} from 'node:fs'
import {approvalReview, fromQuotes} from './src/deal-desk.mjs'
import {chain} from './src/retention.mjs'

const usage = 'Use --demo, --book book.json, or --quotes options.csv --now tick. Add --json for automation.'
const money = n => n === null ? 'unavailable' : 'USD '+(n/100).toFixed(2)
function summary(item) {
  if (item.state === 'HOLD')
    return ['HOLD   No joint price or release proposal.', item.reason || item.unavailable, item.next]
      .filter(Boolean).join('\n')
  const lines = [item.state+'   Flexible contribution '+money(item.flexible_minor)]
  if (item.reason) return lines.concat(item.reason).join('\n')
  for (const row of item.single) lines.push('Keep '+row.id+' alone    '+money(row.cost_minor))
  lines.push('Keep all    '+money(item.keeping_all_minor), 'Joint cost    '+money(item.joint_cost_minor))
  if (item.displaced_jobs.length) lines.push('Displaced    '+item.displaced_jobs.join(', '))
  if (item.minimum_releases) {
    lines.push('Smallest release to recover the optimum')
    for (const way of item.releases) lines.push('   Release '+way.release.join(', ')+'    Use '+way.selection.join(', '))
  }
  lines.push(item.next, 'Local comparison only. No approval or reservation.')
  return lines.join('\n')
}
try {
  const args = process.argv.slice(2)
  const json = args.includes('--json')
  if (json) args.splice(args.indexOf('--json'),1)
  const [mode, path, tick, now] = args
  const input = () => {
    if (statSync(path).size > 2000000) throw new TypeError('LIMIT')
    return readFileSync(path,'utf8').replace(/^\uFEFF/,'')
  }
  let raw
  if (args.length === 1 && mode === '--demo') raw = chain()
  else if (args.length === 2 && mode === '--book') raw = JSON.parse(input())
  else if (args.length === 4 && mode === '--quotes' && tick === '--now' && /^(0|[1-9][0-9]{0,9})$/.test(now))
    raw = fromQuotes(input(), Number(now))
  else throw new TypeError('USAGE')
  const books = Array.isArray(raw) ? raw : [raw]
  if (!books.length || books.length > 500) throw new TypeError('BATCH')
  const results = books.map(approvalReview)
  console.log(json ? JSON.stringify(Array.isArray(raw) ? results : results[0], null, 2)
    : results.map(summary).join('\n\n'))
  if (results.some(x => x.state === 'HOLD')) process.exitCode = 3
} catch (error) {
  const code = /^[A-Z0-9_]{1,40}$/.test(error.message) ? error.message : 'CHECK_FILE'
  const help = ['SIZE','FANOUT','BOUND','POOLS','HEADER_OR_ROW_LIMIT'].includes(code)
    ? 'Use at most six jobs, three options per job and four one-unit pools in USD cents. Do not split shared pools.'
    : usage
  console.error(JSON.stringify({state:'INVALID', code, help}))
  process.exitCode = 2
}
