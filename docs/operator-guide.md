# Prepare a decision for the deal desk

[Overview](../README.md) · [Quote table and JavaScript API](desk.md) · [Worked rows](../examples/approvals.csv)

**Decision owner** — Sales and delivery owners must agree which promises are flexible. Finance supplies a common contribution basis. The calculation identifies a question to ask before anyone negotiates a change.

## Reconstruct the $790

The six rows describe three jobs with two eligible placements each. The capacity on a day belongs to the pool. It is repeated on each eligible row and must never be summed across rows.

| Constraint | Selected placements | Calculation |
| --- | --- | ---: |
| Both promises stand | RM and XT | $1,250 + $985 = $2,235 |
| Renewal stays | RM, NT and XF | $1,250 + $890 + $885 = $3,025 |
| Expansion stays | NM, RF and XT | $890 + $1,150 + $985 = $3,025 |

Friday has capacity, but Inbound cannot use it. The $790 comes from adding Inbound at $890 and moving one commitment at a $100 cost. It is conditional contribution. There is no cash receipt or probability adjustment.

## Run a different book

Copy [approvals.csv](../examples/approvals.csv) outside this directory. Each row must describe one available job-to-pool choice. Use simple opaque codes, a single USD cost basis and a shared integer clock. Set `prior=1` on a previous selection. Set `locked=1` when the choice cannot be reopened. Never soften a binding commitment for the sake of a higher result.

```sh
node approval.mjs --quotes examples/approvals.csv --now 7 --json
```

Keep the file as a single connected set. Splitting overlapping pools into separate jobs or runs creates artificial capacity. Pool capacity is 0 or 1. Maximum size is six jobs, three choices per job and four pools. Model a larger shared system outside this example.

### Two independent challenges

1. **Protect a customer.** Set `locked` on RM in a copy. The release proposal can only mention XT. Read `releases` and check which placement moves. Fixed commitments are outside the remaining flexible value.
2. **Price the threshold.** Reduce `minor` on both Inbound options from `89000` to `10000`. Adding Inbound now pays for the $100 move exactly. Confirm `joint_cost_minor` is zero. A tie in contribution gives no economic reason to inconvenience a customer.

## Interpret the response

| Field or exit | Use |
| --- | --- |
| `required` | Prior choices being priced together. Keep locked obligations separate. |
| `single` | Cost of each prior choice alone. These costs are not additive. |
| `releases` | Smallest alternative sets that recover the best feasible value. Each entry includes a complete placement selection for inspection. |
| `review_before` | First invalid quote tick in the current comparison. Reconfirm terms at that boundary. |
| Exit 2 | Invalid file, eligibility flag, header or bound. Correct the input. |
| Exit 3 | Hold. No actionable release proposal. Obtain valid terms or resolve the conflicting commitments. |

### Challenge an expired quote

```sh
node approval.mjs --quotes examples/approvals.csv --now 10 --json
```

Expect `HOLD` with an unavailable joint price and no suggested releases. Never change the clock to recover expired terms. [The exercise](../try-case.mjs) demonstrates a new quote edition at the same tick.

### What if Monday is unavailable?

In a copy of the original table, set `locked=1` for RM. Set `capacity=0` for **both** Monday placements, RM and NM. Leave the quote clock at 7. The customer commitment still exists even though delivery capacity is gone. Expect exit 3, a Monday deficit and empty `selected` and `releases` lists. The output withholds each price. Escalate the shortfall to Delivery. Restore capacity only after confirming availability.

## Prepare the approval note

> Inbound cannot take Friday. Either existing customer could move there for $100 under the supplied terms. Ask the approval owner to confirm which customer can move before tick 10. Reopening one choice could recover $790. No reassignment has been made.

Attach the current quote edition, owner, clock, relevant placement IDs, binding obligations, unpriced customer impact and next review time. If neither customer can move, retain both promises and document why the third job cannot fit.
