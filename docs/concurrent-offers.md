# Can both sellers release an offer?

Run the fictional print workshop locally with Python 3.12 and its standard library.

```sh
python -I -B -S concurrent_offers.py
python -I -B -S concurrent_offers.py --audit
python -I -B -S check_concurrent_offers.py
```

Read **revision A/B** first. Each shift has two crews. Standing work takes one crew each at mid and late. A private booking takes one more crew early. The studio knows the standing work and sees the offered shifts.

| Plan | Ink | Trim | Possible private shifts |
| --- | --- | --- | --- |
| A | early | mid | early, late |
| B | early | late | early, mid |
| Swap | mid | early | early, late |

B replaces A's allocation. The studio remembers both plans and can deduce **early**. Reversing the order gives the same disclosure. The swap preserves both possibilities. In **first fit**, a public rule prefers putting both jobs early. Seeing A means that preferred plan failed, which also identifies early.

## Compare the checks

Each column replays identical requests in a fresh database. **Capacity** checks only current crew availability. **Snapshot** checks all rules at the seller's saved step. **Atomic** locks the SQLite writer before checking the retry key, permission, load, public ordering and recipient histories. It commits the decision and resulting state in one journal row. The tests also force two connections to contend for a file lock, retry the busy writer and reopen the database.

`--audit` prints private JSON by case and mode. Follow `trace` in order. Each entry contains the event, receipt, outcome and state after the step. Fresh decisions include `current` evidence and, where applicable, the checked `snapshot`. Compare physical fits with explanations under the public rule and the remaining possibilities per recipient. Only `buyer.plan` represents visible output. Keep the journal, receipts and diagnostics private.

Counts record unsafe releases at the step they occurred, even after a correction. One action can appear in multiple categories. A singleton reveals a shift. Zero explanations indicate inconsistent evidence and block atomic release. An outside merge can expose past facts even after cancellation.

## Replay a different order

```python
from concurrent_offers import examples, replay

cases = {name: (initial, events) for name, initial, events in examples()}
initial, events = cases["revision A/B"]
report = replay(initial, events[::-1], mode="atomic")
assert [row["outcome"] for row in report["trace"]] == ["ACCEPT", "HOLD"]
```

`replay(initial, events, *, mode="atomic")` accepts plain dictionaries and an ordered iterable. Modes are `capacity`, `snapshot` and `atomic`. It returns `initial`, `trace`, separate `counts` and `unresolved` step numbers. Invalid inputs raise `ValueError`.

- Supply `capacity` and `reserved` as shift-to-count maps, a fixed `private_slot` and a list of permitted `sellers`. Optional `priority` maps each affected offer to plans in public first-fit order.
- An `offer` event has `op="offer"`, `key`, `seller`, `offer`, a job-to-shift `plan`, an `audience` list and `read` (0 for initial state or an earlier step). Each job uses one crew. Reusing an offer name replaces its active plan. A `join` uses the same fields except offer and plan, permanently pooling recipients' past and future observations.
- A `correct` event replaces `reserved`. A `withdraw` removes a seller, a `cancel` frees an offer and a `merge` records uncontrolled audience pooling. Supply `op` and the corresponding field (`reserved`, `seller`, `offer` or `audience`).
- On offers and joins, `signal=True` records interest only. `lost=True` hides the acknowledgement. Repeat without that flag to recover the original outcome without another effect. The key binds operation, seller, audience set and any offer and plan. Changed intent returns `CONFLICT`. Use a fresh key for a new decision.

For separate connections, call `initialize(db, initial, mode="atomic")` once, then `apply(db, event)` for each receipt and `audit(db)` for the report. Use idle connections to one local SQLite file. A busy timeout raises `sqlite3.OperationalError`.

This simulation trusts the local inputs and models one fixed private booking. It excludes refusal timing, other side information, remote delivery and real authorization. Nothing is sent or booked outside SQLite.
