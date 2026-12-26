"""Check notice ordering, frontier, expiry and exact conflicts on fictional data."""
import argparse
from copy import deepcopy
from itertools import combinations, product
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--reply-dir", type=Path, required=True)
args = parser.parse_args()
sys.path.insert(0, str(ROOT))
from renewal_options import conflict, plan
sys.path.insert(0, str(args.reply_dir.resolve()))
import renewal_evidence as e

source = e.read(args.reply_dir / "example/renewal.json")
policy = e.read(ROOT / "examples/renewal.json")
result = plan(e, source, policy)
assert result["priority"] == ["R-17", "R-09"] and result["state"] == "HOLD"
a, b = (result["cases"][k]["current"] for k in result["priority"])
assert a["notice_by"] < b["notice_by"] and a["renewal"] > b["renewal"]
assert (a["currency"], b["currency"]) == ("USD", "EUR")
ten, fourteen, sixteen = a["trials"]
assert ten["frontier"] == ["fast", "reserve"] and ten["expired"] == ["lapsed"]
assert ten["options"]["fast"]["margin_minor"] == 34000
assert ten["options"]["slow"]["dominated_by"] == ["reserve"]
assert ten["options"]["late"]["failed"] == ["timing"]
assert ten["options"]["floor"]["failed"] == ["margin"]
assert ten["tradeoffs"] == [dict(left="fast", right="reserve",
                                 left_advantages=["higher_margin_rate", "earlier_notice"],
                                 right_advantages=["lower_price", "more_capacity"])]
assert fourteen["frontier"] == ["reserve"] and fourteen["base_frontier_lost"] == ["fast"]
assert fourteen["single"]["failed"] == ["capacity"]
assert not sixteen["frontier"] and sixteen["minimal_conflict"] == ["budget", "margin"]
assert a["experiment"] == dict(single_infeasible=2, frontier_suggestions=3, frontier_infeasible=0,
                               scenarios=3, empty_frontiers=1, reviewer_minutes=None)
assert result["human_gate"] and result["authority"] == "none" and result["external_actions"] == 0

# Check every three-row failure matrix for three independent constraints.
labels = "abc"
sets = [set(c) for n in range(4) for c in combinations(labels, n)]
for matrix in product(sets, repeat=3):
    actual = set(conflict(matrix))
    solutions = [s for s in sets if all(s & row for row in matrix)]
    if solutions:
        assert actual in solutions and len(actual) == min(map(len, solutions))
    else:
        assert not actual


def scenario(**changes):
    data = deepcopy(policy)
    data["cases"]["R-17"].update(changes)
    return plan(e, source, data)["cases"]["R-17"]["current"]["trials"][0]


rule = policy["cases"]["R-17"]
fast = rule["options"][0]
assert scenario(options=[dict(fast, expires="2027-02-23")])["minimal_conflict"] == ["expiry"]
assert scenario(options=[dict(fast, lead_days=7, capacity=10)], budget_minor=110000,
                min_margin_bps=3090)["frontier"] == ["fast"]
assert scenario(options=[fast], min_margin_bps=3091)["minimal_conflict"] == ["margin"]
for change in (dict(currency="EUR"), dict(demand=[True, 10]), dict(suggested="missing"),
               dict(options=[fast, fast]), dict(options=[dict(fast, currency="EUR")]),
               dict(options=[dict(fast, capacity=-1)]), dict(options=[dict(fast, discount_minor=11000)])):
    try:
        scenario(**change)
    except ValueError:
        continue
    raise AssertionError(change)
for bad in (dict(policy, scope="elsewhere"), dict(policy, source_sha256="0" * 64),
            dict(policy, cases={"R-17": rule})):
    try:
        plan(e, source, bad)
    except ValueError:
        continue
    raise AssertionError("accepted drift")
print("PASS priority, currency isolation, expiry, sensitivity, tradeoffs and 512 conflict matrices")
