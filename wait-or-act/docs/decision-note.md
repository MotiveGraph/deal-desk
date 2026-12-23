# How long can the seller afford to wait for an answer?

**Take the two-minute question to the deal owner.** The protected outcome is $1,050. The worst loss relative to acting immediately is $50. The last possible wait in this example is five minutes.

## Run the first decision

From the module folder, run these commands one at a time with the [documented runtime](../README.md). They create a new folder of fictional data next to the checkout. Use an empty destination. Leave the first folder unchanged for comparison.

```sh
node handoff.mjs --init ../../wait-or-act-input
node handoff.mjs --folder ../../wait-or-act-input
```

Expect **`REVIEW` (exit 0)**. Check the [first decision](example-decision.json) before interpreting a nonzero exit. The program cannot authorize an operational change.

## Change one thing

Create a second copy of the practice data.

```sh
node handoff.mjs --init ../../wait-or-act-second
```

Use `examples/late.json` from the repository in place of `policy.json` in a new practice copy.

```sh
node handoff.mjs --folder ../../wait-or-act-second
```

Expect **`HOLD` (exit 3)**. The six-minute delay loses the fallback. Worst loss rises to $1,150. Recheck the immediate option before asking the customer anything. Compare the [second decision](changed-decision.json) with the first. An invalid or unverified input supplies no decision amounts.

## Take it to the owner

**Deal owner** · Bring the deadline, fallback owner, cost of waiting, confidence assumptions and the latest available response time. The result is a prompt for review. No request is sent.

Keep this note in the approved internal system. Use a reference to restricted evidence instead of copying rows into the note.

| Record | What the next person needs |
| --- | --- |
| Decision | The request, scope and action still blocked |
| Evidence | Source revision, cutoff with timezone and private reference |
| Accountability | Responsible owner, original deadline and next review time |
| Resolution | Decision, approving person, time and a way to check the result |

## Check the next cycle

Track how often replies arrive before the last safe minute. Compare realized waiting cost with the prior forecast and retain unanswered requests in the denominator.

[Map your data](bring-your-data.md) · [Operating limits](operator-guide.md) · [Return to Wait or Act](../README.md)
