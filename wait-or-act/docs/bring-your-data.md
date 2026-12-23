# Bring your own data

[Overview](../README.md) · [Operator guide](operator-guide.md) · [Workflow contract](../workflow.json) · [Decision schema](decision.schema.json)

**Deal owner** · Decide whether to ask for a clarification while a fallback remains valuable.

[Map the files](#input-map) · [Read the decision](#what-to-take-to-the-meeting) · [Run the supplied case](#reproduce-the-supplied-decision)

## Set up a separate folder

Use Node.js 22.18 from the root of a complete copy. The commands use the standard library. No service or package installation is required.

Run both lines once unchanged to practice. The first creates a new sibling folder containing fictional inputs. The second reads that folder and returns the same decision in supplied mode. A copied example is still fictional.

~~~sh
node handoff.mjs --init ../../wait-or-act-input
node handoff.mjs --folder ../../wait-or-act-input
~~~

Work in an approved private location. Keep originals read-only. Collect one complete, authorized cut and replace the examples together. Use opaque IDs wherever the contract permits. Keep credentials and unrelated records out.

## Input map

| File relative to the new folder | Example in this project |
| --- | --- |
| `policy.json` | [examples/early.json](../examples/early.json) |

Set the question delay and the exclusive deadlines in whole minutes. Unknown response weights cannot justify a question here. HOLD applies to asking, even if the immediate option is still available. Use the linked approval command for a deal desk output.

**Change one thing in a practice copy.** Use examples/late.json as policy.json. At six minutes the fallback expires. The worst loss increases to $1,150.

[See the changed decision](changed-decision.json) · Expected state `HOLD`.

## What to take to the meeting

**Deal owner** — Read `worst_loss` with `floor_ok` before considering a weighted answer. `last_wait_minutes` sets the boundary for this policy. Recalculate if an option expires or its terms change.

Confirm the fallback deadline and the cost of silence before choosing whether to wait.

| What the command checks | What the owner still needs to establish |
| --- | --- |
| Yes, no and silence outcomes | Accuracy of response weights |
| Strict expected gain and floor | Real permissions at a future reply |
| Deadline and remaining delay budget | Contact or acceptance |

Read the two columns independently. They list the scope of the review and the questions outside it.

## Save the decision privately

Append `--save` and a new path outside the project to an example or folder run. For a separate receipt from the practice folder, run the line below.

~~~sh
node handoff.mjs --folder ../../wait-or-act-input --save ../../wait-or-act-decision.json
~~~

The result contains a state, an owner, the scope of the check and the next action. Completed checks also include facts and a fingerprint of the input bytes, controls, workflow and edition. A match supports repeatability. It cannot authenticate the person or system that supplied the files.

| Exit | Meaning | Owner action |
| --- | --- |
| 0 | REVIEW or successful setup | Read the evidence before approving any change. |
| 3 | HOLD | Keep the restriction in force. Follow the next action. |
| 4 | UNVERIFIED | Reacquire missing, changed or out-of-scope evidence. |
| 2 | INVALID or command error | Check the parameters, formats and output path. Ignore any incomplete output. |

Recheck the option cut, remaining time, minimum result and weights. Keep missing response evidence explicit.

A completed replay and a decision answer different questions. The replay can pass while the decision is HOLD. Missing evidence can also cause a parser to reject a file. Treat every nonzero status as a stop.

## Reproduce the supplied decision

~~~sh
node handoff.mjs --describe
node handoff.mjs --example
~~~

**REVIEW** · At two minutes, the worst loss is $50. Five minutes is the last acceptable wait.

The immediate option, the floor and the response weights all matter. The yes share must strictly exceed the stated fraction. The example uses a standalone policy. A linked offer can have a different threshold.

[Inspect the fictional decision](example-decision.json). Review the question internally. Recheck permission and the deadline at reply.

## Local operating limits

- Only the named files are read from the input folder. Extra files are ignored. Use regular local files, up to 8 MiB each and 32 MiB combined. Individual engines can impose tighter limits.
- Review runs use a temporary local copy and reread the named inputs before returning facts. Use an approved temporary directory. An interrupted run can leave temporary files.
- Keep amounts in the reported currency and unit. Never add overlapping exposure across reports. A missing value is unknown.
- Keep the receipt private. It can expose commercial values even without raw rows. Recheck source freshness, permissions and earlier decisions before taking action. No command here sends, writes back to a provider or grants approval.

[Privacy and reporting](../../SECURITY.md)
