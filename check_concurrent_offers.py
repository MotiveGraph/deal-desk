"""Exercise the offer journal with scripted inputs and real SQLite contention."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
from itertools import permutations, product
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Event
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from concurrent_offers import MODES, apply, audit, examples, initialize, replay


START = dict(capacity=dict(early=2, mid=2, late=2), reserved=dict(mid=1, late=1),
             private_slot="early", sellers=["north", "south"])
A = dict(op="offer", seller="north", key="one", offer="print", audience=["room"],
         plan=dict(ink="early", trim="mid"), read=0)
B = dict(A, key="two", seller="south", plan=dict(ink="early", trim="late"))
SWAP = dict(B, plan=dict(trim="early", ink="mid"))
LEFT = dict(A, offer="flyer", plan=dict(flyer="mid"))
RIGHT = dict(B, offer="poster", plan=dict(poster="mid"))


def outcomes(report):
    return [row["outcome"] for row in report["trace"]]


class Offers(unittest.TestCase):
    def test_independent_witness(self):
        # Free crews after standing reservations, one row per private booking.
        rows = {"early": (1, 1, 1), "mid": (2, 0, 1), "late": (2, 1, 0)}
        for event, demand in ((A, (1, 1, 0)), (B, (1, 0, 1)), (SWAP, (1, 1, 0))):
            fits = sorted(s for s, free in rows.items() if all(x <= y for x, y in zip(demand, free)))
            result = replay(START, [event])["trace"][0]
            self.assertEqual(result["current"]["physical"], fits)
            self.assertEqual(result["after"]["seen"]["room"], fits)
            self.assertEqual(result["buyer"], {"plan": event["plan"]})

    def test_last_crew(self):
        for order in ([LEFT, RIGHT], [RIGHT, LEFT]):
            for mode in MODES:
                report = replay(START, order, mode=mode)
                stale = mode == "snapshot"
                self.assertEqual(outcomes(report), ["ACCEPT", "ACCEPT" if stale else "HOLD"])
                self.assertEqual(report["counts"]["overbooking"], int(stale))
                self.assertEqual(report["counts"]["excess_disclosure"], 0)
                self.assertEqual(report["trace"][1]["current"]["usage"]["mid"], 3)

    def test_replacement_and_swap(self):
        for order in ([A, B], [B, A]):
            for mode in MODES:
                report = replay(START, order, mode=mode)
                first, second = report["trace"]
                self.assertTrue(second["current"]["checks"]["capacity"])
                self.assertEqual(second["current"]["remaining"], {"room": ["early"]})
                self.assertEqual(report["counts"]["excess_disclosure"], int(mode != "atomic"))
                if mode == "atomic":
                    self.assertEqual(second["outcome"], "HOLD")
                    self.assertEqual(second["after"], first["after"])
                    self.assertNotIn("buyer", second)
                else:
                    self.assertEqual(second["after"]["active"], {"print": order[1]["plan"]})
        for order in ([A, SWAP], [SWAP, A]):
            report = replay(START, order)
            self.assertEqual(outcomes(report), ["ACCEPT", "ACCEPT"])
            self.assertEqual(report["trace"][-1]["after"]["seen"], {"room": ["early", "late"]})
            self.assertFalse(any(report["counts"].values()))

    def test_correction_both_directions(self):
        busy = dict(op="correct", reserved=START["reserved"])
        quiet = dict(op="correct", reserved={"late": 1})
        old = dict(A, plan=dict(ink="mid", trim="mid"))
        for order in ([old, dict(B, read=1)], [dict(B, read=1), old]):
            events = [busy, *order, quiet]
            initial = dict(START, reserved=quiet["reserved"])
            stale = replay(initial, events, mode="snapshot")
            self.assertEqual(stale["counts"]["overbooking"], 1)
            self.assertEqual(stale["trace"][-1]["after"]["reserved"], quiet["reserved"])
            guarded = replay(initial, events)
            self.assertEqual([row["event"]["key"] for row in guarded["trace"] if row["effect"]], ["two"])
        self.assertEqual(replay(START, [quiet, old], mode="snapshot")["counts"]["unnecessary_refusals"], 1)
        self.assertEqual(outcomes(replay(START, [quiet, old]))[-1], "ACCEPT")

    def test_joint_inbox_and_irreversible_merge(self):
        independent = [A, dict(B, audience=["hall"]), dict(op="cancel", offer="print")]
        join = dict(op="join", key="join", seller="north", read=0, audience=["hall", "room"])
        guarded = replay(START, [*independent, join])
        self.assertEqual(outcomes(guarded), ["ACCEPT", "ACCEPT", "RECORDED", "HOLD"])
        self.assertEqual(guarded["trace"][-1]["after"]["active"], {})
        self.assertEqual(guarded["trace"][-1]["after"]["seen"],
                         {"hall": ["early", "mid"], "room": ["early", "late"]})
        external = replay(START, [*independent, dict(op="merge", audience=join["audience"])])
        self.assertEqual(external["counts"]["excess_disclosure"], 1)
        self.assertEqual(external["trace"][-1]["after"]["seen"], {"hall": ["early"], "room": ["early"]})
        # Both future delivery to a joined group and direct audience expansion matter.
        self.assertEqual(outcomes(replay(START, [join, A, dict(B, audience=["hall"])])),
                         ["ACCEPT", "ACCEPT", "HOLD"])
        self.assertEqual(outcomes(replay(START, [A, dict(B, audience=["hall", "room"])]))[-1], "HOLD")

    def test_public_order(self):
        priority = {"print": [dict(ink="early", trim="early"), A["plan"]]}
        run = replay(dict(START, priority=priority), [A])
        witness = run["trace"][0]["current"]
        self.assertEqual(witness["physical"], ["early", "late"])
        self.assertEqual(witness["explanations"], ["early"])
        self.assertEqual(outcomes(run), ["HOLD"])
        other = replay(dict(START, private_slot="late", priority=priority), [A])
        self.assertFalse(other["trace"][0]["current"]["checks"]["priority"])

    def test_first_fit_by_enumeration(self):
        # Independently simulate each world by removing one free crew per job.
        shifts = ["early", "mid", "late"]
        plans = [dict(ink=i, trim=t) for i, t in product(shifts, repeat=2)]
        for preferred, requested in permutations(plans, 2):
            ranks = [preferred, requested]
            winners = []
            for private in shifts:
                for plan in ranks:
                    crews = ["early", "early", "mid", "late"]
                    crews.remove(private)
                    try:
                        for shift in plan.values():
                            crews.remove(shift)
                    except ValueError:
                        continue
                    if plan == requested:
                        winners.append(private)
                    break
            for private in shifts:
                initial = dict(START, private_slot=private, priority={"print": ranks})
                row = replay(initial, [dict(A, plan=requested)])["trace"][0]
                self.assertEqual(row["current"]["explanations"], sorted(winners))
                self.assertEqual(row["effect"], private in winners and len(winners) >= 2)

    def test_withdrawal_and_multiple_failures(self):
        events = [A, dict(op="withdraw", seller="south"), dict(B, signal=True)]
        for mode in MODES:
            result = replay(START, events, mode=mode)
            for category in ("missing_authority", "excess_disclosure"):
                self.assertEqual(result["counts"][category], int(mode != "atomic"))
            self.assertEqual(result["counts"]["overbooking"], 0)
            self.assertEqual(outcomes(result)[-1], "HOLD" if mode == "atomic" else "ACCEPT")

    def test_lost_ack_and_identity(self):
        lost = dict(A, lost=True, audience=["room", "hall"])
        retry = dict(A, read=1, audience=["hall", "room"])
        with closing(sqlite3.connect(":memory:")) as db:
            initialize(db, START)
            self.assertEqual(apply(db, lost), {"outcome": "UNKNOWN"})
            self.assertEqual(audit(db)["unresolved"], [1])
            apply(db, dict(op="withdraw", seller="north"))
            for change in (dict(seller="south"), dict(offer="other"), dict(audience=["hall"]),
                           dict(plan=B["plan"])):
                self.assertEqual(apply(db, dict(retry, **change))["outcome"], "CONFLICT")
            self.assertEqual(audit(db)["unresolved"], [1])
            self.assertEqual(apply(db, retry), dict(outcome="ACCEPT", step=1))
            self.assertEqual(apply(db, dict(retry, key="new"))["outcome"], "HOLD")
            report = audit(db)
            self.assertEqual(sum(row["effect"] for row in report["trace"]), 1)
            self.assertFalse(any(report["counts"].values()))
            self.assertTrue(all("buyer" not in row for row in report["trace"][1:]))
        holds = replay(START, [A, dict(B, lost=True), B])
        self.assertEqual(outcomes(holds), ["ACCEPT", "HOLD", "HOLD"])
        self.assertEqual(holds["trace"][-1]["original"], 2)

    def test_rollback(self):
        with closing(sqlite3.connect(":memory:")) as db:
            initialize(db, START)
            before = audit(db)
            for change in (dict(audience=[]), dict(read=True), dict(read=1), dict(plan={"ink": "absent"}),
                           dict(key=""), dict(approved=True), dict(lost=1)):
                with self.assertRaises(ValueError):
                    apply(db, dict(A, **change))
                self.assertEqual(audit(db), before)
            db.execute("""CREATE TRIGGER stop AFTER INSERT ON journal
                          BEGIN SELECT RAISE(ABORT, 'stop'); END""")
            with self.assertRaises(sqlite3.IntegrityError):
                apply(db, A)
            self.assertFalse(db.in_transaction)
            self.assertEqual(audit(db), before)
            db.execute("DROP TRIGGER stop")
            self.assertEqual(apply(db, A), dict(outcome="ACCEPT", step=1))

    def test_recovery_after_reopen(self):
        with TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder) / "receipts.sqlite"
            with closing(sqlite3.connect(path, autocommit=True)) as writer:
                initialize(writer, START)
                self.assertEqual(apply(writer, dict(A, lost=True)), {"outcome": "UNKNOWN"})
                self.assertFalse(writer.in_transaction)
            with closing(sqlite3.connect(path)) as reader:
                apply(reader, dict(op="cancel", offer="print"))
                self.assertEqual(apply(reader, A), {"outcome": "ACCEPT", "step": 1})
                report = audit(reader)
                self.assertEqual(report["unresolved"], [])
                self.assertEqual(report["trace"][-1]["after"]["active"], {})
                self.assertEqual(report["trace"][0]["receipt"], {"outcome": "UNKNOWN"})

    def test_scripted_comparisons(self):
        for name, initial, events in examples():
            original = deepcopy((initial, events))
            for mode in MODES:
                report = replay(initial, events, mode=mode)
                self.assertEqual(events, [step["event"] for step in report["trace"]])
                if mode == "atomic" and name != "outside merge":
                    self.assertFalse(any(report["counts"].values()), name)
            self.assertEqual(original, (initial, events))

    def test_separate_writers(self):
        for first, second in ((LEFT, RIGHT), (RIGHT, LEFT), (A, B), (B, A), (A, SWAP),
                              (A, A), (A, dict(B, key=A["key"]))):
            with self.subTest(first=first, second=second), TemporaryDirectory(dir=ROOT) as folder:
                path = Path(folder) / "workshop.sqlite"
                locked, contended = Event(), Event()

                def hold_writer(sql):
                    # Pause inside apply, after BEGIN IMMEDIATE and before commit.
                    if sql.startswith("INSERT INTO journal"):
                        locked.set()
                        contended.wait(5)

                def compete():
                    with closing(sqlite3.connect(path, timeout=0)) as db:
                        self.assertTrue(locked.wait(5))
                        try:
                            with self.assertRaises(sqlite3.OperationalError) as error:
                                apply(db, second)
                            self.assertEqual(error.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
                        finally:
                            contended.set()
                        db.execute("PRAGMA busy_timeout=5000")
                        return apply(db, second)

                with closing(sqlite3.connect(path)) as db, ThreadPoolExecutor(1) as pool:
                    initialize(db, START)
                    db.set_trace_callback(hold_writer)
                    future = pool.submit(compete)
                    self.assertEqual(apply(db, first)["outcome"], "ACCEPT")
                    self.assertTrue(contended.is_set())
                    receipt = future.result(timeout=10)
                with closing(sqlite3.connect(path)) as reopened:
                    result = audit(reopened)
                    self.assertEqual(result, replay(START, [first, second]))
                    self.assertEqual(receipt["outcome"], outcomes(result)[1])
                    self.assertEqual(sum(row["effect"] for row in result["trace"]), 2 if second == SWAP else 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
