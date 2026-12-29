"""Replay a fictional inbound discount against the exclusive reply deadline."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parent
REFERENCE = ROOT / "examples/reviewed-offer.json"


class Commitment(unittest.TestCase):
    def combined(self, *args, state, code=0, reason=None):
        command = [sys.executable, "-I", "-B", "-S", "agent.py", "combined", *map(str, args)]
        proc = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=90)
        self.assertEqual(proc.returncode, code, (proc.stdout, proc.stderr))
        result = json.loads(proc.stdout)
        self.assertEqual(result["state"], state, result)
        self.assertEqual(result.get("reason"), reason)
        self.assertEqual(result["authority"], "none")
        self.assertEqual(result["external_actions"], 0)
        if state != "COPIED" and reason != "STALE_RECEIPT":
            self.assertEqual(result["binding"]["approval"], "NOT_GRANTED")
        else:
            self.assertNotIn("binding", result)
        if state == "UNVERIFIED":
            self.assertNotIn("facts", result)
        return result

    def test_discount_and_reply_cutoff(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            packet, receipt = base / "packet", base / "original.json"
            self.combined("init", packet, "--strict", state="COPIED")
            original = ("run", packet, "--at", 7, "--reference", REFERENCE)
            before = self.combined(*original, "--save", receipt, state="REVIEW")
            self.assertEqual(before["facts"]["release_value_minor"], 79000)
            self.assertEqual(self.combined(*original, "--expect", receipt, state="REVIEW"), before)

            # The same $40 discount applies whichever day Inbound takes.
            quotes = packet / "approvals.csv"
            with quotes.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            discounted = []
            for row in rows:
                if row["job"] == "Inbound":
                    row["minor"] = str(int(row["minor"]) - 4000)
                    discounted.append(row["id"])
            self.assertCountEqual(discounted, ["NM", "NT"])
            with quotes.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)

            self.combined(*original, "--expect", receipt, state="UNVERIFIED", code=4,
                          reason="STALE_RECEIPT")
            stale = self.combined(*original, state="UNVERIFIED", code=4, reason="OPTION_SET_CHANGED")
            self.assertEqual(stale["binding"]["state"], "UNVERIFIED")

            # Separate fictional review with explicit expected amounts, independent of the CSV.
            reference = base / "revised.json"
            reviewed = json.loads(REFERENCE.read_bytes())
            reviewed["revision"] = "terms-4"
            offer = json.loads((packet / "offer.json").read_bytes())
            for key in ("NM", "NT"):
                reviewed["options"][key]["minor"] = "85000"
                reviewed["offer"]["option_revisions"][key] = "v2"
                offer["option_revisions"][key] = "v2"
            reviewed["policy"]["policy"]["premium"]["value"] = 298500
            reference.write_text(json.dumps(reviewed), encoding="utf-8")
            (packet / "offer.json").write_text(json.dumps(offer), encoding="utf-8")
            policy_path = packet / "policy.json"
            policy = json.loads(policy_path.read_bytes())
            policy["policy"]["premium"]["value"] = 298500

            # With a two-minute wait, minute 8 is already too late to ask.
            for minute, reply in ((7, 9), (8, 10), (9, 11), (10, 12)):
                with self.subTest(minute=minute):
                    policy["policy"]["now"] = minute
                    policy_path.write_text(json.dumps(policy), encoding="utf-8")
                    args = ("run", packet, "--at", minute, "--reference", reference)
                    if minute == 10:
                        self.combined(*args, state="UNVERIFIED", code=4, reason="OUTSIDE_VALIDITY")
                        continue
                    if reply == 9:
                        result = self.combined(*args, state="REVIEW")
                        self.assertEqual(result["facts"]["timing_choice"], "ASK_FOR_REVIEW")
                    else:
                        result = self.combined(*args, state="HOLD", code=3,
                                               reason="REPLY_AT_OR_AFTER_EXPIRY")
                        self.assertNotEqual(result["facts"]["timing_choice"], "ASK_FOR_REVIEW")
                    binding, facts = result["binding"], result["facts"]
                    self.assertEqual(binding["state"], "BOUND")
                    self.assertEqual(binding["task_key"], before["binding"]["task_key"])
                    self.assertNotEqual(binding["options_sha256"], before["binding"]["options_sha256"])
                    self.assertEqual((binding["reply_at"], binding["valid_until"]), (reply, 10))
                    self.assertEqual(facts["last_wait_minutes"], {7: 2, 8: 1, 9: None}[minute])
                    self.assertEqual(facts["flexible_minor"], 298500)
                    self.assertEqual(facts["committed_minor"], 223500)
                    self.assertEqual(facts["release_value_minor"], 75000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
