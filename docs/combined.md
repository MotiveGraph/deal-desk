# Check a reply deadline against the quote

A buyer wants an answer by the end of a call. Keeping the renewal and expansion leaves $2,235. Releasing a commitment could raise contribution to $3,025. Asking costs $50. Is there enough time to ask?

The review prices the actual quote, then passes that result to [Wait or Act](../wait-or-act/README.md). It checks the decision clock, both contribution values and the exclusive expiry. It never reserves capacity or contacts a buyer.

## Verify a specific offer

Use combined/2 for an identity check. A commercial owner supplies a [scoped quote](../examples/offer.json), the full alternatives CSV and the policy. Separate review evidence comes from a steward's [approved reference](../examples/reviewed-offer.json) outside the packet. These files illustrate the structure. For real use obtain the reference independently, preserve its revision and verify its provenance before the run. Never approve by constructing both sides from the same export.

~~~sh
python -I -B -S agent.py combined example --strict
python -I -B -S agent.py combined init ../scoped-offer --strict
python -I -B -S agent.py combined run ../scoped-offer --at 7 --reference examples/reviewed-offer.json --save ../terms.json
python -I -B -S agent.py combined run ../scoped-offer --at 7 --reference examples/reviewed-offer.json --expect ../terms.json
~~~

BOUND means the scoped object, offer, quote revision, option revisions, issuer, contribution basis, duty, USD units, minute clock, validity and every alternative agree with the supplied register. The register also fixes the policy, permissions and allowed delay scenarios. When using a column map, the steward must supply its exact file SHA-256 in the reference. The reference is an operator-supplied assertion. A digest detects drift but cannot authenticate the reviewer. An unrelated branch decision never approves an offer.

At minute seven, try three minutes of waiting. A reply at expiry is too late. Change only the requested delay to two and run a fresh review without the earlier expectation. The task key stays the same. The input fingerprint changes. A corrected decision still requires a human review.

Eligible dates describe possible desk assignments. A buyer's right to demand a particular date, when that choice becomes known, and who controls it require separate evidence. This solver does not price that option or infer a right from eligibility. The reply time is the decision minute plus the proposed delay. Verify that time against the exclusive expiry.

## Advisory timing only

The two-file combined/1 command below reports UNBOUND. Use it for a price and timing illustration. It cannot substantiate an identity link. A scoped packet with a missing reference stops instead of silently using this mode.


Use Python 3.12 and Node.js 22.18 or newer. Run from the Deal Desk root. Choose fresh private output paths.

```sh
python -I -B -S agent.py combined example
python -I -B -S agent.py combined init ../offer
python -I -B -S agent.py combined run ../offer --at 7 --save ../offer-review.json
```

The starter is fictional. For real work replace both files in the packet and set the actual decision minute.

| Input | What the owner supplies |
| --- | --- |
| [approvals.csv](../templates/approvals.csv) | Current pool capacity, prior commitments, option values and expiries. [Fields and units](export-fields.md). |
| [policy.json](../wait-or-act/examples/with-approval.json) | A separately reviewed minimum, asking cost, delay, relative response weights, time limits and permission flags. Use the same quote clock and integer USD cents. |
| `--at` | Whole decision minute. It must match `policy.now`. |

For custom quote headers use [an approved layout](agent-run.md#reuse-an-export-layout) with `--map ../layout.json` on the combined run. Keep raw exports, layouts and receipts out of Git.

## Read the decision

At minute 7 both options expire at minute 10. A two-minute delay leaves the fallback available. The worst loss is $50. Try a delay of 3 in the fictional policy. The reply now lands at expiry and the review keeps the clarification on hold.

| Exit | Meaning |
| --- | --- |
| 0 | Take the timing recommendation to the owner. No approval has been granted. |
| 2 | Repair malformed input, missing files or the runtime. |
| 3 | Stop. A quote is unavailable, a release adds no value or the proposed wait fails a check. |
| 4 | Reconcile the policy and quote or restore a consistent snapshot. |

Matching values and clock are consistency checks. The owner must also verify that both files cover the same offer. This model uses small option books with up to six jobs, three options per job and four one-unit pools. Do not split a shared pool to force a larger book through the model.

## Existing users

Keep using `node approval.mjs` or `python -I -B -S agent.py example` for price only. The timing module lives under `wait-or-act/`. From the root, use `python -I -B -S agent.py wait-or-act example`. Inside that module, the existing `node wait.mjs`, `node handoff.mjs` and `agent.py` commands still work. Keep the whole checkout together.

[Timing policy guide](../wait-or-act/docs/operator-guide.md) · [Timing module rights](../wait-or-act/RIGHTS.md) · [Original releases](https://github.com/MotiveGraph/wait-or-act/releases)
