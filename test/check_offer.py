"""A price match does not identify an offer. All cases must stay local and advisory."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def run(*args, code=0):
    p = subprocess.run([sys.executable, "-I", "-B", "-S", "agent.py", "combined", *map(str, args)],
                       cwd=ROOT, capture_output=True)
    result = json.loads(p.stdout)
    assert p.returncode == code and result["authority"] == "none" and result["external_actions"] == 0, result
    return result


def check():
    assert run("example")["binding"]["state"] == "UNBOUND"
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        packet, prior = base / "quotes", base / "initial.json"
        run("init", packet, "--strict")
        reference = ROOT / "examples/reviewed-offer.json"
        args = ["run", packet, "--reference", reference, "--at", "7"]
        before = run(*args, "--save", prior)
        assert before["binding"]["state"] == "BOUND" and before["binding"]["approval"] == "NOT_GRANTED"
        assert run(*args, "--expect", prior) == before
        assert run("run", packet, "--at", "7", code=4)["reason"] == "REFERENCE_REQUIRED"
        quotes = packet / "approvals.csv"
        original = quotes.read_bytes()
        for old, new in ((b"Quote5", b"Quote6"), (b"Desk", b"DeskB"), (b"Renew", b"Working"),
                         (b"NT,Inbound", b"NT2,Inbound"), (b"88500", b"88499")):
            quotes.write_bytes(original.replace(old, new))
            assert run(*args, code=4)["binding"]["state"] == "UNVERIFIED"
        quotes.write_bytes(original.rstrip() + b"\nNN,Inbound,Fri,1,1,1,0,0,Quote5,onboard,Desk,10\n")
        assert run(*args, code=4)["reason"] == "OPTION_SET_CHANGED"
        assert run(*args, "--expect", prior, code=4)["reason"] == "STALE_RECEIPT"
        quotes.write_bytes(original)
        mapping = base / "map.json"
        fields = original.decode().splitlines()[0].split(",")
        mapping.write_text(json.dumps({"schema": "revenue-columns/1", "tool": "deal-desk", "approved": True,
                                      "tables": {"approvals.csv": {"fields": {k: k for k in fields}, "ignore": []}}}))
        assert run(*args, "--map", mapping, code=4)["reason"] == "MAPPING_CHANGED"
        policy = packet / "policy.json"
        doc = json.loads(policy.read_bytes())
        doc["policy"]["delay"] = 3
        policy.write_text(json.dumps(doc))
        hold = run(*args, code=3)
        assert hold["reason"] == "REPLY_AT_OR_AFTER_EXPIRY" and hold["binding"]["task_key"] == before["binding"]["task_key"]
        doc["policy"]["now"] = 10
        policy.write_text(json.dumps(doc))
        assert run(*args[:-1], "10", code=4)["reason"] == "OUTSIDE_VALIDITY"
    print("Offer identity, competing options, time boundary, mapping and repeat checks passed.")


if __name__ == "__main__":
    check()
