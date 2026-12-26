"""Revalidate one reviewed plan against an offline decision-context/1 impact."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from offer_binding import KEY, canonical, require

ROOT = Path(__file__).resolve().parent
TYPES = dict(quote="revision", price_minor="minor", unit="unit", options="options",
             policy="revision", schedule="schedule", owner="seller", seats="quantity",
             expiry="instant", reviewer="role")
REQUIRED = set(TYPES) - {"reviewer"}


def digest(data):
    return sha256(canonical(data)).hexdigest()


def fields(row, keys):
    require(type(row) is dict and row.keys() == set(keys.split()), "SHAPE")


def instant(value):
    require(type(value) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value),
            "CLOCK")
    datetime.fromisoformat(value)
    return value


def validate_fact(row, name, receipt, view):
    fields(row, "entity scope predicate id type value valid_from valid_to observed_at supersedes evidence_ref")
    parent = row["supersedes"]
    require(parent is None or (KEY.fullmatch(parent) and parent != row["id"]), "LINEAGE")
    require(row["predicate"] == name and row["type"] == TYPES[name]
            and all(row[k] == receipt[k] for k in ("scope", "entity"))
            and KEY.fullmatch(row["id"]) and instant(row["observed_at"]) <= view["known_at"]
            and instant(row["valid_from"]) <= view["valid_at"]
            and (row["valid_to"] is None or view["valid_at"] < instant(row["valid_to"])), "VISIBILITY")
    pointer = row["evidence_ref"]
    fields(pointer, "cut_id record sha256")
    require(type(pointer["record"]) is int and pointer["record"] > 0
            and KEY.fullmatch(pointer["cut_id"]) and re.fullmatch("[a-f0-9]{64}", pointer["sha256"]), "POINTER")
    value = row["value"]
    if name == "expiry":
        instant(value)
    elif name in ("price_minor", "seats"):
        require(type(value) is int and 0 <= value < 10**14 and (name != "seats" or 0 < value < 10**6), "NUMBER")
    elif name == "unit":
        require(value in ("USD-cent", "EUR-cent", "CAD-cent", "GBP-penny"), "UNIT")
    elif name == "owner":
        require(re.fullmatch("seller-[a-f0-9]{24}", value), "OWNER")
    elif name in ("options", "schedule"):
        require(type(value) is dict and 1 <= len(value) <= 32, "SET")
        for key, item in value.items():
            require(KEY.fullmatch(key), "SET_ID")
            if name == "options":
                fields(item, "price_minor revision rival")
                require(KEY.fullmatch(item["revision"]) and type(item["price_minor"]) is int
                        and 0 <= item["price_minor"] < 10**14 and type(item["rival"]) is bool, "OPTION")
            else:
                fields(item, "start end")
                require(instant(item["start"]) < instant(item["end"]), "SCHEDULE")
    else:
        require(KEY.fullmatch(value), "LABEL")


def verify(receipt, plan):
    fields(plan, "schema scope entity approval reviewed_by register_sha256 before_sha256 bindings paths")
    fields(receipt, "schema query scope entity authority external_actions simulation state before after "
           "register_sha256 affected unaffected paths tasks expired new_task_keys sha256")
    require(receipt["schema"] == "decision-context/1" and receipt["query"] == "impact"
            and receipt["simulation"] is False and receipt["authority"] == "none"
            and type(receipt["external_actions"]) is int and receipt["external_actions"] == 0
            and digest({k: v for k, v in receipt.items() if k != "sha256"}) == receipt["sha256"], "RECEIPT")
    target = plan["approval"]
    require(plan["schema"] == "reviewed-plan/1" and KEY.fullmatch(target) and KEY.fullmatch(plan["reviewed_by"])
            and re.fullmatch("deal-[a-f0-9]{24}", plan["entity"]) and re.fullmatch("[a-f0-9]{64}", plan["scope"])
            and re.fullmatch("[a-f0-9]{64}", plan["register_sha256"])
            and all(receipt[k] == plan[k] for k in ("scope", "entity", "register_sha256"))
            and digest(receipt["before"]) == plan["before_sha256"], "REFERENCE")
    before, after = receipt["before"], receipt["after"]
    revisions, positions = {}, {}
    for view in (before, after):
        fields(view, "facts corrections valid_at known_at")
        instant(view["valid_at"])
        instant(view["known_at"])
        require(type(view["facts"]) is dict, "FACTS")
        for name in TYPES.keys() & view["facts"].keys():
            row = view["facts"][name]
            validate_fact(row, name, receipt, view)
            # A revision ID and a source position each name one immutable row.
            position = row["evidence_ref"]["record"]
            require(revisions.setdefault(row["id"], row) == row
                    and positions.setdefault(position, row["id"]) == row["id"], "CONFLICTING_RECORD")
    require(after["known_at"] >= before["known_at"] and "reviewer" in after["facts"], "CLOCK_ORDER")
    expected = plan["bindings"]
    require(type(expected) is dict and expected.keys() == REQUIRED
            and canonical({k: before["facts"][k]["value"] for k in REQUIRED}) == canonical(expected)
            and max(before["known_at"], before["valid_at"]) < expected["expiry"], "PLAN")
    paths = receipt["paths"][target]
    require(type(paths) is list and [{k: p[k] for k in ("fact", "steps")} for p in paths] == plan["paths"]
            and {p["fact"] for p in paths} == REQUIRED, "COVERAGE")
    current = after["facts"]
    expired = "expiry" in current and max(after["known_at"], after["valid_at"]) >= current["expiry"]["value"]
    require(receipt["expired"] is expired, "EXPIRY")
    changed = {k for k in REQUIRED if k not in current or canonical(expected[k]) != canonical(current[k]["value"])}
    if expired:
        changed.add("expiry")
    for p in paths:
        fields(p, "fact steps changed")
        require(p["steps"] and p["steps"][-1]["approval"] == target
                and p["changed"] is (p["fact"] in changed), "PATH")
    task_key = digest(["context-task/1", plan["scope"], plan["entity"], target])
    reviewer = current["reviewer"]["value"]
    tasks = [t for t in receipt["tasks"] if t["approval"] == target]
    require(receipt["new_task_keys"] in ([], [t["task_key"] for t in receipt["tasks"]])
            and (target in receipt["affected"]) == bool(changed)
            and (target in receipt["unaffected"]) != bool(changed)
            and receipt["state"] == ("HOLD" if receipt["affected"] else "REVIEW")
            and [t["approval"] for t in receipt["tasks"]] == receipt["affected"], "IMPACT")
    expected_task = dict(approval=target, causes=sorted(changed), reviewer=reviewer, human_gate=True, task_key=task_key)
    require(canonical(tasks) == canonical([expected_task] if changed else []), "TASK")
    return changed, expired, task_key, reviewer


def review(receipt, plan):
    changed, expired, key, reviewer = verify(receipt, plan)
    rows = receipt["after"]["facts"]
    causes = []
    for name in sorted(changed):
        reason = "DRIFT"
        if name not in rows:
            reason = "MISSING"
        elif name == "expiry" and expired:
            reason = "EXPIRED"
        elif name == "options":
            prior = plan["bindings"]["options"]
            if any(opt["rival"] and not prior.get(k, {}).get("rival") for k, opt in rows[name]["value"].items()):
                reason = "NEW_RIVAL"
        causes.append(dict(fact=name, reason=reason, before=receipt["before"]["facts"][name]["evidence_ref"],
                           after=rows[name]["evidence_ref"] if name in rows else None))
    # The declared rule is disjunctive. Any one drift suffices and the empty
    # set cannot fire it. Report every cause separately from a single witness.
    uncertain = not REQUIRED <= rows.keys() or any(
        step["status"] != "confirmed" for path in plan["paths"] for step in path["steps"])
    minimality = "NOT_APPLICABLE" if not causes else "UNPROVEN" if uncertain else "PROVEN_FOR_DECLARED_RULE"
    sufficient = sorted(changed) if uncertain else sorted(changed)[:1]
    return dict(schema="plan-review/1", state="HOLD" if causes else "REVIEW", scope=plan["scope"],
                entity=plan["entity"], approval=plan["approval"], receipt_sha256=receipt["sha256"],
                plan_sha256=digest(plan), task_key=key, reviewer=reviewer, causes=causes, expired=expired,
                sufficient=sufficient, minimality=minimality, human_gate=True, authority="none", external_actions=0,
                next_step="Recheck the plan with its owner." if causes else "Take the bound plan to human review.")


def read(path):
    def unique(pairs):
        row = dict(pairs)
        require(len(row) == len(pairs), "DUPLICATE")
        return row

    require(path.is_file() and path.stat().st_size <= 8_388_608, "SIZE")
    return json.loads(path.read_text("utf-8-sig"), object_pairs_hook=unique,
                      parse_constant=lambda _: require(False, "NUMBER"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("impact", type=Path)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    try:
        result = review(read(args.impact), read(args.plan))
        if args.save:
            path = Path(os.path.abspath(args.save))
            require(path.suffix == ".json" and not path.is_relative_to(ROOT) and path.resolve() == path, "DESTINATION")
            fd = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
        print(json.dumps(result, sort_keys=True))
        return 3 if result["causes"] else 0
    except (ValueError, KeyError, TypeError, OSError, RecursionError, OverflowError, IndexError, AttributeError):
        print(json.dumps(dict(state="UNVERIFIED", reason="CHECK_PLAN_AND_IMPACT", authority="none", external_actions=0)))
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
