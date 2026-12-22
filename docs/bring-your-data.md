# Bring your own data

[Overview](../README.md) · [Operator guide](operator-guide.md) · [Workflow contract](../workflow.json) · [Decision schema](decision.schema.json)

**Commercial owner** · Measure the joint cost of holding commitments while an alternative is feasible.

[Map the files](#input-map) · [Read the decision](#what-to-take-to-the-meeting) · [Run the supplied case](#reproduce-the-supplied-decision)

## Set up a separate folder

Use Node.js 22.18 from the root of a complete copy. The commands use the standard library. No service or package installation is required.

Run both lines once unchanged to practice. The first creates a new sibling folder containing fictional inputs. The second reads that folder and returns the same decision in supplied mode. A copied example is still fictional.

~~~sh
node handoff.mjs --init ../deal-desk-input
node handoff.mjs --folder ../deal-desk-input --at 7
~~~

Work in an approved private location. Keep originals read-only. Collect one complete, authorized cut and replace the examples together. Use opaque IDs wherever the contract permits. Keep credentials and unrelated records out.

## Input map

| File relative to the new folder | Example in this project |
| --- | --- |
| `approvals.csv` | [examples/approvals.csv](../examples/approvals.csv) |

Record the tick and deadline using the same clock. Prices and contributions use USD cents. When the options expire, unavailable values are null. Do not book a null opportunity cost as zero.

- `--at` — Nonnegative whole minute on the quote clock.

Replace every example control when reviewing another period. No control defaults apply to a supplied folder.

**Change one thing in a practice copy.** Use --at 10 in the practice run. Compare the held result with minute 7. Check missing values before reporting a zero cost.

[See the changed decision](changed-decision.json) · Expected state `HOLD`.

## What to take to the meeting

**Commercial owner** — Compare `flexible` with `both_fixed`. Their difference is `cost_of_commitments`. Use `minimum_releases` to size the negotiation. Open the detailed calculation to see the options.

Check the value of one release against the specific work it displaces. Confirm who can change terms.

| What the command checks | What the owner still needs to establish |
| --- | --- |
| Availability at the chosen minute | Real resource reservations |
| Constrained and flexible contribution | Owner consent to release work |
| Number of alternatives and minimum releases | Submit or send |

Read the two columns independently. They list the scope of the review and the questions outside it.

## Save the decision privately

Append `--save` and a new path outside the project to an example or folder run. For a separate receipt from the practice folder, run the line below.

~~~sh
node handoff.mjs --folder ../deal-desk-input --at 7 --save ../deal-desk-decision.json
~~~

The result contains a state, an owner, the scope of the check and the next action. Completed checks also include facts and a fingerprint of the input bytes, controls, workflow and edition. A match supports repeatability. It cannot authenticate the person or system that supplied the files.

| Exit | Meaning | Owner action |
| --- | --- |
| 0 | REVIEW or successful setup | Read the evidence before approving any change. |
| 3 | HOLD | Keep the restriction in force. Follow the next action. |
| 4 | UNVERIFIED | Reacquire missing, changed or out-of-scope evidence. |
| 2 | INVALID or command error | Check the parameters, formats and output path. Ignore any incomplete output. |

Check the option IDs, exact minor units, capacity and exclusive expiry. Reissue any stale approvals.

A completed replay and a decision answer different questions. The replay can pass while the decision is HOLD. Missing evidence can also cause a parser to reject a file. Treat every nonzero status as a stop.

## Reproduce the supplied decision

~~~sh
node handoff.mjs --describe
node handoff.mjs --example
~~~

**REVIEW** · Keeping both commitments costs $790 against the flexible plan.

The flexible schedule earns $3,025 and the fixed one earns $2,235. Two alternatives achieve the same optimum. A single release suffices. Do not add two copies of the $790.

[Inspect the fictional decision](example-decision.json). Show the owner the opportunity cost once. Compare each alternative and its displaced work before changing terms.

## Local operating limits

- Only the named files are read from the input folder. Extra files are ignored. Use regular local files, up to 8 MiB each and 32 MiB combined. Individual engines can impose tighter limits.
- Review runs use a temporary local copy and reread the named inputs before returning facts. Use an approved temporary directory. An interrupted run can leave temporary files.
- Keep amounts in the reported currency and unit. Never add overlapping exposure across reports. A missing value is unknown.
- Keep the receipt private. It can expose commercial values even without raw rows. Recheck source freshness, permissions and earlier decisions before taking action. No command here sends, writes back to a provider or grants approval.

[Privacy and reporting](../SECURITY.md) · [Type and illustration notices](design/README.md)
