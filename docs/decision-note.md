# Can the team keep both commercial promises?

**Take the conflict to the commercial owner.** The flexible plan earns $3,025 of contribution. Locking both terms leaves $2,235. The combined cost is $790 even though either promise alone costs zero.

## Run the first decision

From the repository root, run these commands one at a time with the [documented runtime](../README.md). They create a new folder of fictional data next to the checkout. Use an empty destination. Leave the first folder unchanged for comparison.

```sh
node handoff.mjs --init ../deal-desk-input
node handoff.mjs --folder ../deal-desk-input --at 7
```

Expect **`REVIEW` (exit 0)**. Check the [first decision](example-decision.json) before interpreting a nonzero exit. The program cannot authorize an operational change.

## Change one thing

Create a second copy of the practice data.

```sh
node handoff.mjs --init ../deal-desk-second
```

Change `--at 7` to `--at 10` in the folder command. Leave both commitments in place.

```sh
node handoff.mjs --folder ../deal-desk-second --at 10
```

Expect **`HOLD` (exit 3)**. The quote has expired. The joint price is withheld. A missing price cannot be treated as a zero-cost change. Obtain fresh evidence from the issuer. Compare the [second decision](changed-decision.json) with the first. An invalid or unverified input supplies no decision amounts.

## Take it to the owner

**Commercial owner** · Show both alternatives that release one commitment. Compare the recovered contribution, which buyer would have to accept a change and how long the supporting quote remains valid.

Keep this note in the approved internal system. Use a reference to restricted evidence instead of copying rows into the note.

| Record | What the next person needs |
| --- | --- |
| Decision | The request, scope and action still blocked |
| Evidence | Source revision, cutoff with timezone and private reference |
| Accountability | Responsible owner, original deadline and next review time |
| Resolution | Decision, approving person, time and a way to check the result |

## Check the next cycle

For every exception, compare the contribution after all active commitments with the flexible baseline. Track concessions with no current quote separately.

[Map your data](bring-your-data.md) · [Operating limits](operator-guide.md) · [Return to Offer Design](../README.md)
