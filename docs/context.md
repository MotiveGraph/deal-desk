# Recheck one plan after its evidence changes

A fictional terms decision relied on twelve seats, an assigned seller, a price and a specialist slot. A later review found nine seats, a new seller and a different price. The same reviewer can inspect the unchanged schedule without reopening staffing.

Run the offline preview from Deal Desk with Python 3.12.

~~~sh
python -I -B -S plan_review.py examples/context/impact.json examples/context/plan.json
python -I -B -S check_context.py
~~~

Expect the first command to exit 3 with `HOLD`. The [impact](../examples/context/impact.json) came from Approval Graph at a January 5 business date and January 9 observation cutoff. The [separate reviewed plan](../examples/context/plan.json) describes the original terms decision. The output names desk-b as reviewer. Its three causes are `owner`, `price_minor` and `seats`. For each, look up the before and after cut IDs, source record positions and hashes. Ask the commercial owner to recheck the plan. No specialist is assigned and no approval is granted.

## How much evidence forces a review?

Under this plan's rule, any single binding change requires review. The empty set cannot trigger a review of the valid original plan. Each detected change alone can, so one fact is sufficient and minimal. The example chooses `owner` first in lexical order. It still reports every observed cause. Address all causes before another review.

| Field in `plan-review/1` | Meaning |
| --- | --- |
| `causes` | All detected binding changes and their evidence. Reasons include DRIFT, NEW_RIVAL, EXPIRED and MISSING. |
| `sufficient` | One witness for the declared rule when proved, otherwise the full conservative set |
| `minimality` | PROVEN_FOR_DECLARED_RULE for complete confirmed paths, UNPROVEN for missing evidence or a less certain path, NOT_APPLICABLE when no change requires review |
| `task_key` | Same identity for a scope, deal and approval through reviewer transfers |
| `human_gate` | A human must decide what happens next. Authority is always none and external actions always zero. |

Minimality applies to changed predicates in this disjunctive rule. It says nothing about the cheapest repair, an optimal allocation, the smallest set of source rows or undeclared dependencies. An entire option set is one predicate. A rival can affect the decision even if the selected quote and price do not change.

## What must agree?

1. Keep an independently reviewed `reviewed-plan/1` with the deal, scope, approval, reviewer, original snapshot digest and register digest. Retain the full list of terms paths without their later change flags. Keep the original immutable quote and policy revision IDs, owner, seat count, per-seat price, currency unit, complete option map, specialist slots and expiry. Options include rival flags, revisions and prices. Each slot includes a UTC start and end.
2. Supply a real comparison of the fictional cuts as `decision-context/1` with `query` set to `impact`. The reader refuses simulations, inconsistent tasks, stale references and unsupported fact types. The current reviewer may differ from the original reviewer. Commercial ownership is a separate binding.
3. Compare values against the reviewed plan. The later of the observation and business clocks reaching expiry is enough to reopen terms. A changed option, rival, slot, policy, unit or quote revision also reopens it. A miss on another approval alone leaves this plan at `REVIEW`.
4. Retain both inputs. Digests are SHA-256 over sorted compact UTF-8 JSON with ASCII escapes. The graph receipt digest excludes its own `sha256`. Reconcile original records with CRM Diff and replay Approval Graph to verify lineage. This reader checks the declared terms paths and selected evidence. It cannot authenticate a reviewer, independently discover omitted facts, or detect replacement of all trusted inputs together.

Exit 0 means ready for human review, 3 means a held plan and 4 means the evidence or destination could not be verified. Add `--save` with a new JSON path outside the checkout to keep the local result. No external service or installation is required. The [focused checks](../check_context.py) exercise the full example, isolated changes, malformed evidence, clock boundaries and unproven minimality.

This preview uses fictional examples only. Existing [offer binding and timing](combined.md) remain available with their own inputs. These JSON records use a UTC timeline and cannot be substituted for the solver's minute clock or CSV files. Deal Desk code and this guide use the [project license](../LICENSE). The fictional graph interchange and accompanying plan under `examples/context` retain the [MIT notice](../examples/context/LICENSE). No artwork or fonts are included in the interchange.
