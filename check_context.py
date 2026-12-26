"""Check the frozen fictional impact against a separate plan and exercise drift."""
from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan_review import TYPES, digest, read, review

ROOT = Path(__file__).resolve().parent
fixture = ROOT / "examples/context"
impact, plan = read(fixture / "impact.json"), read(fixture / "plan.json")
result = review(impact, plan)
assert result["state"] == "HOLD" and result["authority"] == "none" and result["external_actions"] == 0
assert result["minimality"] == "PROVEN_FOR_DECLARED_RULE" and result["sufficient"] == ["owner"]
assert [r["fact"] for r in result["causes"]] == ["owner", "price_minor", "seats"]
assert result["task_key"] == next(t["task_key"] for t in impact["tasks"] if t["approval"] == "terms")


def seal(data):
    data["sha256"] = digest({k: v for k, v in data.items() if k != "sha256"})
    return data


def reject(data, reference=plan):
    try:
        review(seal(data), reference)
    except ValueError:
        return
    raise AssertionError("unexpected acceptance")


for name in TYPES:
    altered = deepcopy(impact)
    altered["after"]["facts"][name]["type"] = "wrong"
    reject(altered)
for change in (dict(authority="granted"), dict(external_actions=False), dict(query="what-if"),
               dict(simulation=True), dict(expired=True), dict(tasks=[]), dict(scope="a" * 64)):
    reject(dict(impact, **change))
for key in ("scope", "entity", "register_sha256", "before_sha256"):
    reject(deepcopy(impact), dict(plan, **{key: "f" * 64}))
altered = deepcopy(impact)
altered["after"]["facts"]["price_minor"]["observed_at"] = "2027-01-10T00:00:00Z"
reject(altered)
altered = deepcopy(impact)
altered["after"]["facts"]["seats"].update(id="seats-1", supersedes=None)
reject(altered)
altered = deepcopy(impact)
altered["after"]["facts"]["owner"]["evidence_ref"]["record"] = 1
reject(altered)
reject(dict(impact, new_task_keys=["unexpected"]))
altered = deepcopy(impact)
altered["paths"]["terms"].pop()
reject(altered)
altered = deepcopy(impact)
altered["tasks"][-1]["causes"].remove("seats")
reject(altered)
for name in plan["bindings"]:
    stale = deepcopy(plan)
    stale["bindings"].pop(name)
    reject(deepcopy(impact), stale)

# Change only the certainty of a reviewed path. A conservative hold remains.
alternate, reference = deepcopy(impact), deepcopy(plan)
for data in (alternate["paths"]["terms"], reference["paths"]):
    data[1]["steps"][0]["status"] = "inferred"
reviewed = review(seal(alternate), reference)
assert reviewed["minimality"] == "UNPROVEN" and reviewed["sufficient"] == ["owner", "price_minor", "seats"]


def single_change(name=None, value=None):
    # A locally constructed receipt isolates a single rule from the full example.
    data = deepcopy(impact)
    data["after"] = deepcopy(data["before"])
    data["after"]["known_at"] = "2027-01-12T00:00:00Z" if name == "expiry" else "2027-01-09T00:00:00Z"
    data["expired"] = name == "expiry"
    if name and name != "expiry":
        row = data["after"]["facts"][name]
        row.update(value=value, supersedes=row["id"], id=name + "-new", observed_at=data["after"]["known_at"])
        row["evidence_ref"] = dict(record=13, cut_id="edition-9", sha256=digest([name, value]))
    data.update(affected=[], unaffected=[], tasks=[], new_task_keys=[])
    for key, paths in data["paths"].items():
        for path in paths:
            path["changed"] = path["fact"] == name
        if any(p["changed"] for p in paths):
            data["affected"].append(key)
            task_key = digest(["context-task/1", data["scope"], data["entity"], key])
            data["tasks"].append(dict(approval=key, task_key=task_key, reviewer="desk-a", causes=[name], human_gate=True))
            data["new_task_keys"].append(task_key)
        else:
            data["unaffected"].append(key)
    data["state"] = "HOLD" if name else "REVIEW"
    return review(seal(data), plan)


clear = single_change()
assert clear["state"] == "REVIEW" and clear["minimality"] == "NOT_APPLICABLE" and clear["sufficient"] == []
for name, value in dict(price_minor=12000, quote="q17-v2", policy="new", unit="CAD-cent", seats=11,
                        schedule={"alternate": plan["bindings"]["schedule"]["onboarding"]},
                        expiry=None, options=dict(plan["bindings"]["options"],
                                                  rival=dict(price_minor=12000, revision="r1", rival=True))).items():
    outcome = single_change(name, value)
    assert outcome["state"] == "HOLD" and outcome["sufficient"] == [name]
    assert outcome["causes"][0]["reason"] == {"options": "NEW_RIVAL", "expiry": "EXPIRED"}.get(name, "DRIFT")
print("Passed plan coverage, typed facts, reference checks, independent causes, expiry and limited minimality.")
