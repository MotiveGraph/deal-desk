# Put a deadline on a clarification

The desk can accept $1,100 now. A favorable answer unlocks $1,600. Asking costs $50 regardless of the answer. Silence counts as a separate outcome. Start with `node wait.mjs --demo`.

While both choices remain valid, the expected improvement is `$500 × P(yes) − $50`. A yes rate of exactly 10% breaks even. The desk keeps the immediate choice on a tie. Weights 2, 1 and 1 imply 50% yes for this illustration. Substitute defensible weights or leave them unknown.

| Delay from minute 6 | Fallback | Best available on yes | Worst net result | Loss vs now |
|---|---:|---:|---:|---:|
| 1–5 minutes | $1,100 | $1,600 | $1,050 | $50 |
| 6–7 minutes | expired | $1,600 | −$50 | $1,150 |
| 8 minutes or more | expired | expired | −$50 | $1,150 |

The desk requires at least $1,050 in every branch. A favorable average cannot repair a failed floor. A response at minute 12 is too late for the standard option.

## Use another approval

1. Copy [the policy and permissions](../examples/with-approval.json) outside the repository. Set the minute, delay, fixed fee, guaranteed minimum, exclusive deadlines and option contributions. Use integer USD cents. Record the basis for the weights separately. Use `mass: null` when the mix is unknown.
2. Check source rights, freshness and permission to review with their owners. The two permission checks represent use and reply. The local booleans rehearse those decisions. A host must actually enforce them.
3. Run `node wait.mjs PRIVATE/policy.json`. Compare the selected delay with the intervals on either side of the next expiry. Escalate if there is no safe immediate choice.
4. For a linked calculation, save the UTF-8 JSON from Offer Design's `node approval.mjs --quotes examples/approvals.csv --now 7 --json` as a private file. Run the command below from Exchange.

```sh
node wait.mjs examples/with-approval.json --approval PRIVATE/desk.json
```

The attached desk keeps $2,235 or recovers $3,025. A $50 question now needs a yes rate strictly above **5/79**. At minute 7 either offer expires in three minutes, so the longest useful whole-minute delay is two. The floor is $2,185. A different clock, inconsistent contribution, expired result or an option extending beyond the desk's review window invalidates the handoff. Regenerate both inputs from the same reviewed edition.

`fromApproval` and `waitReview` are available from the package entry point. `ASK_FOR_REVIEW` is an internal recommendation. On reply, recheck the remaining time, actual evidence, terms and permission before taking any action. No contact, acceptance or reservation occurs here.
