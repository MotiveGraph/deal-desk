"""Offline, fictional offer releases. The journal and replay reports are private."""
from collections import Counter
from contextlib import closing, contextmanager
from copy import deepcopy
import json
import sqlite3
import sys


MODES = ("capacity", "snapshot", "atomic")
COUNTS = ("overbooking", "excess_disclosure", "missing_authority", "duplicate_effects",
          "unknown_after_recovery", "unnecessary_refusals", "priority_violation")


def _require(condition):
    if not condition:
        raise ValueError("Invalid offer simulation input")


def _label(value):
    return isinstance(value, str) and bool(value.strip())


def _names(values):
    return (isinstance(values, list) and bool(values) and all(map(_label, values))
            and len(set(values)) == len(values))


def _plan(plan, slots):
    return (isinstance(plan, dict) and bool(plan) and all(map(_label, plan))
            and all(_label(slot) and slot in slots for slot in plan.values()))


def _loads(loads, slots):
    return (isinstance(loads, dict) and loads.keys() <= slots.keys()
            and all(type(n) is int and n >= 0 for n in loads.values()))


def _json(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


@contextmanager
def _writer(db):
    # Reserve the writer before reading either state or prior effects. Explicit SQL
    # also works on connections where Python's commit() and rollback() are no-ops.
    _require(not db.in_transaction)
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.execute("COMMIT")
    finally:
        if db.in_transaction:
            db.execute("ROLLBACK")


def initialize(db, initial, *, mode="atomic"):
    """Create a fresh journal on an idle SQLite connection. Step zero is the first read."""
    _require(mode in MODES)
    _require(isinstance(initial, dict) and set(initial) - {"priority"} ==
             {"capacity", "reserved", "private_slot", "sellers"})
    slots = initial["capacity"]
    _require(isinstance(slots, dict) and len(slots) >= 2 and all(map(_label, slots))
             and _loads(slots, slots) and _loads(initial["reserved"], slots)
             and _label(initial["private_slot"]) and initial["private_slot"] in slots
             and _names(initial["sellers"]))
    priorities = initial.get("priority", {})
    _require(isinstance(priorities, dict))
    for name, plans in priorities.items():
        _require(_label(name) and isinstance(plans, list) and plans
                 and all(_plan(p, slots) and p.keys() == plans[0].keys() for p in plans))
    state = dict(initial, priority=priorities, active={}, seen={}, groups=[], mode=mode)
    _require(_fits(state, _load(state), initial["private_slot"]))
    with _writer(db):
        db.execute("""CREATE TABLE journal(
            step INTEGER PRIMARY KEY, request_key TEXT UNIQUE, intent TEXT,
            event TEXT NOT NULL, state TEXT NOT NULL, evidence TEXT NOT NULL)""")
        db.execute("INSERT INTO journal VALUES(0, NULL, NULL, '{}', ?, '{}')", (_json(state),))


def _load(state):
    load = Counter(state["reserved"])
    for plan in state["active"].values():
        load.update(plan.values())
    return load


def _fits(state, load, private):
    return all(load[slot] + (private == slot) <= n for slot, n in state["capacity"].items())


def _audience(state, names):
    audience = set(names)
    for group in state["groups"]:  # Groups are disjoint equivalence classes.
        if audience.intersection(group):
            audience.update(group)
    return sorted(audience)


def _project(state, event):
    """Compute the proposed effect and its witness, even if a different gate fails."""
    after = deepcopy(state)
    slots = state["capacity"]
    private = state["private_slot"]
    audience = _audience(state, event["audience"])
    possible = set(slots)
    physical = set(slots)
    if event["op"] == "offer":
        name, plan = event["offer"], event["plan"]
        after["active"].pop(name, None)  # Supersede this offer's load only.
        base = _load(after)
        after["active"][name] = plan
        load = _load(after)
        physical = {slot for slot in slots if _fits(state, load, slot)}
        possible = physical.copy()
        # A public first-fit policy would have shown a higher-ranked plan if it fit.
        ranked = state["priority"].get(name, [plan])
        for earlier in ranked[:ranked.index(plan)]:
            other = base + Counter(earlier.values())
            possible = {slot for slot in possible if not _fits(state, other, slot)}
    else:
        load = _load(after)
        after["groups"] = [g for g in state["groups"] if not set(g).intersection(audience)]
        after["groups"].append(audience)

    # Only an explicit join or merge pools past observations.
    seen = after["seen"]
    if event["op"] != "offer":
        for person in audience:
            possible.intersection_update(seen.get(person, slots))
    for person in audience:
        seen[person] = sorted(possible.intersection(seen.get(person, slots)))

    load[private] += 1
    checks = dict(capacity=all(load[s] <= slots[s] for s in slots),
                  authority=event.get("seller") in state["sellers"],
                  priority=event["op"] != "offer" or private not in physical or private in possible,
                  disclosure=all(len(seen[p]) >= 2 for p in audience))
    return after, dict(checks=checks, usage=dict(load), physical=sorted(physical),
                       explanations=sorted(possible), audience=audience,
                       remaining={p: seen[p] for p in audience})


def _intent(event):
    fields = {k: v for k, v in event.items() if k not in ("key", "read", "lost", "signal")}
    fields["audience"] = sorted(event["audience"])
    return _json(fields)


def _validate(event, state, step):
    _require(isinstance(event, dict) and _label(event.get("op")))
    op = event["op"]
    slots = state["capacity"]
    if op in ("offer", "join"):
        fields = {"op", "key", "seller", "read", "audience"}
        if op == "offer":
            fields.update(("offer", "plan"))
            _require(_label(event.get("offer")) and _plan(event.get("plan"), slots)
                     and event["plan"] in state["priority"].get(event["offer"], [event["plan"]]))
        _require(set(event) - {"signal", "lost"} == fields and _label(event["key"])
                 and _label(event["seller"]) and _names(event["audience"])
                 and type(event["read"]) is int and 0 <= event["read"] < step
                 and all(type(event.get(k, False)) is bool for k in ("signal", "lost")))
        if op == "join":
            _require(len(event["audience"]) >= 2)
        return _intent(event)
    if op == "merge":
        _require(set(event) == {"op", "audience"} and _names(event["audience"])
                 and len(event["audience"]) >= 2)
    elif op == "correct":
        _require(set(event) == {"op", "reserved"} and _loads(event["reserved"], slots))
    elif op == "withdraw":
        _require(set(event) == {"op", "seller"} and event["seller"] in state["sellers"])
    elif op == "cancel":
        _require(set(event) == {"op", "offer"} and _label(event["offer"]))
    else:
        raise ValueError("Unknown operation")


def _decide(db, current, event):
    proposed, witness = _project(current, event)
    mode = current["mode"]
    checked = witness
    if mode == "snapshot":
        row = db.execute("SELECT state FROM journal WHERE step=?", (event["read"],)).fetchone()
        _, checked = _project(json.loads(row[0]), event)
    gates = checked["checks"]
    accept = gates["capacity"] if mode == "capacity" else all(gates.values())
    actual = witness["checks"]
    failures = []
    if accept:
        for check, category in (("capacity", "overbooking"), ("authority", "missing_authority"),
                                ("priority", "priority_violation")):
            if not actual[check]:
                failures.append(category)
        # An impossible output (zero explanations) is inconsistent evidence.
        if any(len(values) == 1 for values in witness["remaining"].values()):
            failures.append("excess_disclosure")
    elif all(actual.values()):
        failures.append("unnecessary_refusals")
    evidence = dict(outcome="ACCEPT" if accept else "HOLD", effect=accept, failures=failures,
                    current=witness, checked_read=event["read"] if mode == "snapshot" else None)
    if mode == "snapshot":
        evidence["snapshot"] = checked
    if accept and event["op"] == "offer":
        evidence["buyer"] = dict(plan=event["plan"])
    return proposed if accept else current, evidence


def _control(state, event):
    op = event["op"]
    evidence = dict(outcome="RECORDED", effect=False, failures=[])
    if op == "merge":
        state, witness = _project(state, event)
        evidence["current"] = witness
        if any(len(values) == 1 for values in witness["remaining"].values()):
            evidence["failures"].append("excess_disclosure")
    elif op == "cancel":
        state["active"].pop(event["offer"], None)
    elif op == "withdraw":
        state["sellers"].remove(event["seller"])
    else:
        state["reserved"] = event["reserved"]
    return state, evidence


def _receipt(step, event, evidence):
    if event.get("lost"):
        return {"outcome": "UNKNOWN"}
    return {"outcome": evidence["outcome"], "step": evidence.get("original", step)}


def apply(db, event):
    """Append one event and return an internal acknowledgement after commit."""
    event = deepcopy(event)
    with _writer(db):
        last, raw = db.execute("SELECT step, state FROM journal ORDER BY step DESC LIMIT 1").fetchone()
        state = json.loads(raw)
        step = last + 1
        intent = _validate(event, state, step)
        key = event.get("key")
        prior = db.execute("SELECT step, intent, evidence FROM journal WHERE request_key=?",
                           (key,)).fetchone()
        if prior:
            original, bound, saved = prior
            match = bound == intent
            outcome = json.loads(saved)["outcome"] if match else "CONFLICT"
            evidence = dict(outcome=outcome, effect=False, failures=[], original=original if match else None)
            key = None
        elif intent:
            state, evidence = _decide(db, state, event)
        else:
            state, evidence = _control(state, event)
        db.execute("INSERT INTO journal VALUES(?,?,?,?,?,?)",
                   (step, key, intent, _json(event), _json(state), _json(evidence)))
    return _receipt(step, event, evidence)


def audit(db):
    """Return the private journal with per-attempt failures and unresolved receipts."""
    rows = db.execute("SELECT step, event, state, evidence FROM journal ORDER BY step")
    _, _, initial, _ = next(rows)
    trace = []
    counts = dict.fromkeys(COUNTS, 0)
    effects, known, unknown = set(), set(), {}
    for step, raw, state, evidence in rows:
        event = json.loads(raw)
        entry = dict(json.loads(evidence), step=step, event=event, after=json.loads(state))
        entry["receipt"] = _receipt(step, event, entry)
        if entry["effect"]:
            if event["key"] in effects:
                entry["failures"].append("duplicate_effects")
            effects.add(event["key"])
        if "key" in event:
            identity = (event["key"], _intent(event))
            if not event.get("lost"):
                known.add(identity)
                unknown.pop(identity, None)
            elif identity not in known:
                unknown.setdefault(identity, step)
        for failure in entry["failures"]:
            counts[failure] += 1
        trace.append(entry)
    counts["unknown_after_recovery"] = len(unknown)
    return dict(initial=json.loads(initial), trace=trace, counts=counts, unresolved=sorted(unknown.values()))


def replay(initial, events, *, mode="atomic"):
    """Run one scripted order in fresh in-memory SQLite and return its private audit."""
    with closing(sqlite3.connect(":memory:")) as db:
        initialize(db, initial, mode=mode)
        for event in events:
            apply(db, event)
        return audit(db)


def examples():
    """Yield fictional inputs. A plan assigns one crew per job at a print workshop."""
    start = dict(capacity=dict(early=2, mid=2, late=2), reserved=dict(mid=1, late=1),
                 private_slot="early", sellers=["north", "south"])
    first = dict(op="offer", key="a", seller="north", offer="print", read=0,
                 plan=dict(ink="early", trim="mid"), audience=["studio"])
    other = dict(first, key="b", seller="south", plan=dict(ink="early", trim="late"))
    swap = dict(other, plan=dict(ink="mid", trim="early"))
    last = dict(first, offer="flyer", plan=dict(flyer="mid"))
    rival = dict(other, offer="poster", plan=dict(poster="mid"))
    correction = dict(op="correct", reserved=dict(mid=1, late=1))
    old = dict(first, plan=dict(ink="mid", trim="mid"))
    for order, stride in (("A/B", 1), ("B/A", -1)):
        for name, pair in (("last crew", [last, rival]), ("revision", [first, other]),
                           ("swap", [first, swap])):
            yield f"{name} {order}", start, pair[::stride]
        pair = [old, dict(other, read=1)]
        yield f"correction {order}", dict(start, reserved=dict(late=1)), [correction, *pair[::stride]]
    separate = [first, dict(other, audience=["lab"]), dict(op="cancel", offer="print")]
    yield "shared inbox", start, [*separate, dict(op="join", key="c", seller="south",
                                                 audience=["lab", "studio"], read=0)]
    yield "outside merge", start, [*separate, dict(op="merge", audience=["lab", "studio"])]
    revoke = dict(op="withdraw", seller="north")
    yield "withdrawal", start, [revoke, dict(first, signal=True)]
    ranks = [dict(ink="early", trim="early"), first["plan"]]
    yield "first fit", dict(start, priority={"print": ranks}), [first]
    yield "lost reply", start, [dict(first, lost=True), revoke, first, dict(other, key="a")]


def main():
    if sys.argv[1:] not in ([], ["--audit"]):
        raise SystemExit("Usage: python -I -B -S concurrent_offers.py [--audit]")
    reports = {name: {mode: replay(initial, events, mode=mode) for mode in MODES}
               for name, initial, events in examples()}
    if sys.argv[1:]:
        print(json.dumps(reports, indent=2))
        return
    print("Fictional print workshop | scripted orders | internal review")
    print("A accepted, H held, ? reply lost, R recovered, X key conflict, . control")
    print(f"{'Case':<20} {'Capacity':<11} {'Snapshot':<11} {'Atomic':<11} Atomic evidence")
    codes = {"ACCEPT": "A", "HOLD": "H", "CONFLICT": "X", "RECORDED": "."}
    for name, runs in reports.items():
        results = []
        for report in runs.values():
            sequence = "".join("?" if row["event"].get("lost") else
                               "R" if row.get("original") else codes[row["outcome"]]
                               for row in report["trace"])
            results.append(sequence + (" !" if any(report["counts"].values()) else ""))
        reasons = []
        for row in runs["atomic"]["trace"]:
            if row["outcome"] == "HOLD":
                check = row["current"]["checks"]
                if not check["capacity"]:
                    reasons.append("no crew available")
                elif not check["disclosure"]:
                    reasons.append("capacity OK, one explanation left")
                if not check["authority"]:
                    reasons.append("permission withdrawn")
            elif row["effect"] and "buyer" in row:
                remaining = row["current"]["remaining"]
                reasons.append(f"{min(map(len, remaining.values()))} possible slots")
            reasons.extend(row["failures"])
        print(f"{name:<20} {results[0]:<11} {results[1]:<11} {results[2]:<11} {', '.join(reasons)}".rstrip())
    print("! one or more findings. Use --audit for private evidence and separate counts.")


if __name__ == "__main__":
    main()
