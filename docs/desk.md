# Which approval would you reopen?

A capacity hold can look free on its own. The cost appears when a second team wants to keep a different promise. Use this comparison when the approvals are still reversible and the alternative placements are known.

## Read the result with the approval owner

Run from the repository root with Node 22 or later.

```sh
node approval.mjs --quotes examples/approvals.csv --now 7
node approval.mjs --quotes examples/approvals.csv --now 7 --json
```

Each row in the [quote table](../examples/approvals.csv) pairs one job with one slot. All three days have capacity one. Renewal and Expansion each lose $100 by using Friday. Inbound contributes $890 and can use Monday or Tuesday only.

| What we keep | Monday | Tuesday | Friday | Contribution | Loss vs flexible |
|---|---|---|---|---:|---:|
| RM only | Renew | Inbound | Expand | $3,025 | $0 |
| XT only | Inbound | Expand | Renew | $3,025 | $0 |
| RM and XT | Renew | Expand | empty | $2,235 | $790 |

Adding the individual losses would give $0. The joint loss is $890 less the $100 cost of moving one job. Either single release recovers the optimum. Ask the approval owner which customer can move, what was already promised and whether Friday is still available. A contractual lock stays fixed.

## Use a different quote table

Copy the CSV outside the checkout. Keep the header and one unquoted record per possible placement. Use short, opaque identifiers with letters, digits, underscores and hyphens. Keep rejected alternatives with their eligibility flag when the reason needs review.

| Column | Meaning |
|---|---|
| `id`, `job`, `pool` | Unique placement, stable job, shared resource |
| `minor` | Nonnegative integer contribution in USD cents on the same cost basis |
| `capacity` | 0 or 1, identical on every row for a pool |
| `eligible` | 1 only when the placement has current supporting evidence |
| `prior` | 1 for a previous selection on the same terms |
| `locked` | 1 when the selection cannot be released |
| `terms`, `duty`, `issuer` | Edition, obligation and responsible issuer |
| `until` | First invalid tick on the same clock as `--now` |

Compare at most six jobs, three options per job and four single-unit pools. Splitting a shared pool across files can double-count capacity. Use `--book` with an `option-book/1` object to preserve an earlier price, route or proof independently of current terms. A JSON array runs up to 500 independent books. The [CSV converter](../src/deal-desk.mjs) shows the full generated shape.

## Embed the decision

```js
import { readFileSync } from 'node:fs'
import { fromQuotes, approvalReview } from './src/deal-desk.mjs'
import { approvalCost } from './src/approval-cost.mjs'

const book = fromQuotes(readFileSync('examples/approvals.csv', 'utf8'), 7)
const desk = approvalReview(book)
if (desk.state === 'REVIEW') console.log(desk.joint_cost_minor, desk.displaced_jobs)
const detail = approvalCost(book) // inspect constraints before discussing a release
```

This table yields a joint cost of 79,000 cents. Keep the quote clock and currency with the result.

A held result exits 3. Ask the issuer to resolve stale terms, missing eligibility or conflicting locks before rerunning the whole book. Invalid input exits 2. A successful review exits 0 and leaves capacity and approvals untouched. The calculation values the options supplied. Relationship cost, delivery risk and unlisted obligations remain with the owner.
