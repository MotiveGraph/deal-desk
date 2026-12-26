# Which renewal needs attention first?

R-17 renews May 1 and requires 60 days of notice. R-09 renews April 15 and requires 30 days. **Review R-17 first.** Its March 2 deadline precedes March 16. The signed notice method is the portal. The quoted email exception still needs a signed disposition. No option authorizes contact or commits capacity.

Run from Deal Desk with Python 3.12. Supply the trusted local Reply Desk preview explicitly. Adjust paths if needed.

~~~sh
python -I -B -S renewal_options.py --reply-dir ../../ai-gtm-co/reply-desk ../../ai-gtm-co/reply-desk/example/renewal.json examples/renewal.json
python -I -B -S check_renewal.py --reply-dir ../../ai-gtm-co/reply-desk
~~~

Expect `HOLD` (3), then a passing check (0). Read `priority`, then `cases.R-17.current` in the JSON. The case includes the cited evidence and a calculation at every observed edition. The current calculation uses the supplied February 23 cutoff. Ties use case ID. Overdue cases stay visible. An unresolved exception or an empty scenario frontier holds that case. `REVIEW` (0) still requires a human. Unverified evidence or a broken input binding stops planning with `UNVERIFIED` (4).

## Compare the choices

At ten seats the corrected quote gives two alternatives. **Fast** costs 110,000 USD cents with 34,000 cents of margin, two seats spare and five days to spare. **Reserve** costs 105,000 cents with 29,000 cents of margin, six seats spare and three days to spare. Slow loses to reserve. Floor misses the margin threshold. Late misses the deadline. Lapsed has expired.

| Seats | Fixed suggestion | Feasible frontier | What changed |
| ---: | --- | --- | --- |
| 10 | fast fits | fast, reserve | One offers earlier readiness, the other a lower price |
| 14 | fast lacks capacity | reserve | Four more seats eliminate fast |
| 16 | fast exceeds capacity and budget | empty | Every live option fails budget or margin |

The fixed suggestion fails in two of three scenarios. The recalculated frontiers contain three suggestions across the three scenarios, none infeasible by construction. One scenario offers no choice. `base_frontier_lost` identifies base choices that fail under changed demand. These are equally enumerated fictional scenarios without probabilities. Reviewer minutes are null because no reviewer was timed. The comparison cannot establish time savings or a preferred policy.

## Reproduce the rules

The [policy](../examples/renewal.json) uses `renewal-plan/1`. Its scope, exact case set and independently retained source digest must match Reply Desk. The [planner](../renewal_options.py) imports the trusted local extractor and reruns it on the original JSON. The result is `renewal-options/1`. Approval Graph separately binds `plan_sha256`. Digests use SHA-256 of sorted compact JSON with ASCII escapes, encoded as UTF-8. They detect drift relative to a trusted reference. They cannot attest completeness, consent or authenticity.

- Treat each case independently. Every amount in one case uses the signed quote currency, USD or EUR cents. A mismatch or an extra currency field stops the calculation. There is no FX basis or cross-case monetary total.
- Declare 2–16 distinct positive seat counts with the base first. The fixed suggestion names one of 1–64 offers, assumed available from the first observation until its exclusive selection expiry. Each offer supplies a fixed per-seat discount, per-seat cost, available seats and calendar days to notice readiness. The policy stays constant across editions. Capacity is per alternative. There is no shared-resource allocation.
- Subtract the discount from the signed unit quote, then multiply by seats. Margin equals total less per-seat cost times seats. Compare margin times 10,000 with minimum basis points times total using integers. Only the display rounds down. Budget, capacity and notice deadline are inclusive. Readiness equals evaluation date plus lead days.
- Remove expired offers before comparison. Among feasible offers, prefer lower total price, higher exact margin rate, more spare seats and earlier readiness. An offer dominates another when at least as good on every axis and strictly better on one. Keep ties. Inspect `tradeoffs`, `failed` and `dominated_by`.
- If no live offer fits, enumerate requirement subsets by size, then alphabetical order. Return the first that rules out every live offer. This is a smallest conflict over this finite menu. It says nothing about unlisted offers or the cheapest repair. If every offer expired, the conflict is expiry alone.

Keep the original fictional source and reviewed policy for the matching Approval Graph preview. Every result requires human review. No external actions run.
