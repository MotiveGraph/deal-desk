"""Connect the price of committed capacity to the time available for a reply."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OWNER = "Commercial owner"
DEFAULT = {"at": "7"}
CONTROLS = {"at": "Whole minute on the approval clock, also used by the policy"}
INPUTS = {"approvals.csv": "examples/approvals.csv", "policy.json": "wait-or-act/examples/with-approval.json"}


def evaluate(folder, params):
    os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"
    node = shutil.which("node")
    if not node or not re.fullmatch(r"0|[1-9][0-9]{0,9}", params["at"]):
        return dict(state="INVALID", reason="CLOCK_OR_RUNTIME", next="Check the minute and Node.js runtime.")

    def run(*args):
        p = subprocess.run([node, *args, "--json"], cwd=ROOT, capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=90)
        if p.returncode not in (0, 3):
            return None
        result = json.loads(p.stdout)
        if result.get("authority") != "none" or result.get("external_actions") != 0:
            raise ValueError("Unexpected authority")
        return result

    desk = run("approval.mjs", "--quotes", folder / "approvals.csv", "--now", params["at"])
    if not desk:
        return dict(state="INVALID", reason="QUOTE_INPUT", next="Check the quote rows and shared pools.")
    if desk["state"] != "REVIEW" or not desk["joint_cost_minor"]:
        return dict(state="HOLD", reason="NO_CURRENT_TRADEOFF",
                    next="Check active terms and whether a release would recover any contribution.")
    price = folder / "price.json"
    price.write_text(json.dumps(desk), encoding="utf-8")
    timing = run("wait-or-act/wait.mjs", folder / "policy.json", "--approval", price)
    if not timing:
        return dict(state="UNVERIFIED", reason="POLICY_OR_PRICE_MISMATCH",
                    next="Reconcile the policy, decision minute, contribution and expiry against this quote.")
    selected = timing["selected"]
    safe = (timing["weighted"] and timing["recheck_at_reply"] and selected["floor_ok"]
            and selected["can_flip"] and selected["choice"] == "ASK_FOR_REVIEW")
    return dict(state="REVIEW" if safe else "HOLD",
                facts=dict(unit=desk["unit"], flexible_minor=desk["flexible_minor"],
                           committed_minor=desk["keeping_all_minor"], release_value_minor=desk["joint_cost_minor"],
                           review_before=desk["review_before"], decision_minute=desk["as_of"],
                           requested_wait_minutes=selected["delay"], last_wait_minutes=timing["last_wait"],
                           floor_ok=selected["floor_ok"], worst_loss_minor=selected["worst_loss"],
                           timing_choice=selected["choice"], reasons=selected["reasons"]),
                next="Take the tradeoff to the owner. Recheck permission and terms at reply." if safe else
                     "Keep the clarification on hold. Check the immediate fallback, floor and permissions.")
