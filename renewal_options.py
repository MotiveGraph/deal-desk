"""Compare fictional renewal options at each notice deadline. No booking or contact."""
import argparse
from datetime import timedelta
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import sys


def validate(e, rule):
    e.keys(rule, "currency budget_minor min_margin_bps demand suggested options")

    def bounded(n, lower=0, upper=10**9):
        e.require(type(n) is int and lower <= n <= upper, "RANGE")

    bounded(rule["budget_minor"], 1, 10**15)
    bounded(rule["min_margin_bps"], 0, 10000)
    demand = rule["demand"]
    e.require(type(demand) is list and 2 <= len(demand) <= 16, "DEMAND")
    for n in demand:
        bounded(n, 1, 10**6)
    e.require(len(demand) == len(set(demand)), "DUPLICATE_DEMAND")
    options = rule["options"]
    e.require(type(options) is list and 1 <= len(options) <= 64, "OPTIONS")
    ids = set()
    for option in options:
        e.keys(option, "id discount_minor cost_minor capacity lead_days expires")
        name = e.identifier(option["id"])
        e.require(name not in ids, "DUPLICATE_OPTION")
        ids.add(name)
        e.day(option["expires"])
        bounded(option["capacity"], 0, 10**6)
        bounded(option["lead_days"], 0, 3650)
        bounded(option["cost_minor"])
        bounded(option["discount_minor"])
    e.require(rule["suggested"] in ids, "SUGGESTION")


def conflict(failures):
    """Find a smallest set of requirements ruling out every listed option."""
    names = sorted(set().union(*failures))
    for size in range(1, len(names) + 1):
        for subset in combinations(names, size):
            if all(set(subset).intersection(row) for row in failures):
                return list(subset)
    return []


def objectives(row):
    # All axes maximized. Compare exact margin ratios, even for fractional basis points.
    return (-row["total_minor"], Fraction(row["margin_minor"], row["total_minor"]),
            row["spare_seats"], row["days_left"])


def dominates(a, b):
    return a != b and all(x >= y for x, y in zip(a, b))


def compare(e, rule, quote, notice_by, at, seats):
    rows, expired, scores = {}, [], {}
    for option in rule["options"]:
        name = option["id"]
        if at >= e.day(option["expires"]):
            expired.append(name)
            continue
        price = quote["unit_minor"] - option["discount_minor"]
        e.require(price > 0, "PRICE")
        total = price * seats
        margin = total - option["cost_minor"] * seats
        spare = option["capacity"] - seats
        ready = at + timedelta(days=option["lead_days"])
        slack = (notice_by - ready).days
        tests = dict(budget=total <= rule["budget_minor"],
                     margin=10000 * margin >= rule["min_margin_bps"] * total,
                     capacity=spare >= 0, timing=slack >= 0)
        failed = [k for k, ok in tests.items() if not ok]
        rows[name] = dict(unit_minor=price, total_minor=total, margin_minor=margin,
                          margin_bps_floor=10000 * margin // total, spare_seats=spare,
                          ready=ready.isoformat(), days_left=slack, expires=option["expires"],
                          failed=failed)
        if not failed:
            scores[name] = objectives(rows[name])
    frontier = []
    for name, point in sorted(scores.items()):
        better = [other for other in scores if dominates(scores[other], point)]
        if better:
            rows[name]["dominated_by"] = sorted(better)
        else:
            frontier.append(name)
    failures = [r["failed"] for r in rows.values()] or [["expiry"]]
    single = rule["suggested"]
    axes = ["lower_price", "higher_margin_rate", "more_capacity", "earlier_notice"]
    tradeoffs = []
    for left, right in combinations(frontier, 2):
        pairs = list(zip(axes, scores[left], scores[right]))
        tradeoffs.append(dict(left=left, right=right, left_advantages=[k for k, a, b in pairs if a > b],
                              right_advantages=[k for k, a, b in pairs if a < b]))
    return dict(seats=seats, options=rows, expired=sorted(expired), frontier=frontier,
                tradeoffs=tradeoffs, minimal_conflict=[] if frontier else conflict(failures),
                single=dict(id=single, infeasible=int(single not in scores),
                            failed=["expiry"] if single in expired else rows[single]["failed"]),
                frontier_infeasible=sum(bool(rows[k]["failed"]) for k in frontier))


def snapshot(e, rule, cut, at):
    quote = cut["terms"]["quote"]["value"]
    e.require(quote["currency"] == rule["currency"], "CURRENCY")
    due = e.day(cut["notice_by"])
    trials = [compare(e, rule, quote, due, at, n) for n in rule["demand"]]
    original = trials[0]["frontier"]
    for trial in trials:
        trial["base_frontier_lost"] = [k for k in original if trial["options"][k]["failed"]]
    experiment = dict(reviewer_minutes=None, scenarios=len(trials),
                      single_infeasible=sum(t["single"]["infeasible"] for t in trials),
                      frontier_suggestions=sum(len(t["frontier"]) for t in trials),
                      frontier_infeasible=sum(t["frontier_infeasible"] for t in trials),
                      empty_frontiers=sum(not t["frontier"] for t in trials))
    return dict(document=cut["document"], at=at.isoformat(), currency=quote["currency"],
                renewal=cut["terms"]["renewal"]["value"], notice_by=cut["notice_by"],
                days_to_notice=(due - at).days, trials=trials, experiment=experiment,
                requests=cut["requests"], state="HOLD" if cut["requests"] or
                experiment["empty_frontiers"] else "REVIEW")


def plan(e, source, policy):
    evidence = e.extract(source)
    e.keys(policy, "schema source_sha256 scope cases")
    e.require(evidence["state"] != "UNVERIFIED" and policy["schema"] == "renewal-plan/1"
              and policy["scope"] == evidence["scope"]
              and policy["source_sha256"] == evidence["source_sha256"]
              and type(policy["cases"]) is dict and policy["cases"].keys() == evidence["cases"].keys(),
              "SOURCE_BINDING")
    cases = {}
    for name, case in evidence["cases"].items():
        rule = policy["cases"][name]
        validate(e, rule)
        history = case["history"]
        editions = [snapshot(e, rule, cut, e.day(cut["observed"])) for cut in history]
        current = snapshot(e, rule, history[-1], e.day(evidence["as_of"]))
        cases[name] = dict(owner=case["owner"], marketing=case["marketing"], editions=editions,
                           current=current, evidence=history)
    priority = sorted(cases, key=lambda k: (cases[k]["current"]["notice_by"], k))
    held = any(c["current"]["state"] == "HOLD" for c in cases.values())
    return dict(schema="renewal-options/1", scope=evidence["scope"], as_of=evidence["as_of"],
                state="HOLD" if held else "REVIEW", source_sha256=evidence["source_sha256"],
                plan_sha256=e.digest(policy), priority=priority, cases=cases, **e.GATE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reply-dir", type=Path, required=True, help="Trusted Reply Desk source directory")
    parser.add_argument("source", type=Path)
    parser.add_argument("policy", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.reply_dir.resolve()))
    import renewal_evidence as evidence

    raise SystemExit(evidence.emit(lambda: plan(evidence, evidence.read(args.source), evidence.read(args.policy))))
