#!/usr/bin/env python3
"""Offline regression tests. Run directly; no dependencies or Kafka needed."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from analyze_lag import analyze


def snapshot(timestamp, end, committed):
    return {"cluster": "test", "group": "orders", "timestamp": timestamp,
            "partitions": [{"topic": "orders.created", "partition": 0, "start": 0,
                            "end": end, "committed": committed, "topic_id": "topic-uuid"}]}


class LagTests(unittest.TestCase):
    def setUp(self):
        self.before = snapshot(100, 1000, 900)
        self.after = snapshot(110, 1100, 1050)

    def test_drain_rates_and_eta(self):
        result = analyze(self.before, self.after)
        row = result["partitions"][0]
        self.assertEqual((row["append_rate"], row["commit_rate"], row["lag_growth_rate"]), (10, 15, -5))
        self.assertEqual(row["eta_seconds"], 10)
        self.assertEqual(result["summary"]["lag_after"], 50)

    def test_growing_lag_has_no_eta(self):
        self.after["partitions"][0]["committed"] = 950
        row = analyze(self.before, self.after)["partitions"][0]
        self.assertEqual(row["lag_growth_rate"], 5)
        self.assertIsNone(row["eta_seconds"])

    def test_no_net_drain_has_no_eta(self):
        self.after["partitions"][0]["committed"] = 1000
        self.assertIsNone(analyze(self.before, self.after)["partitions"][0]["eta_seconds"])

    def test_missing_commit_is_unknown(self):
        self.before["partitions"][0]["committed"] = None
        result = analyze(self.before, self.after)
        self.assertEqual(result["partitions"][0]["status"], "missing_commit")
        self.assertIsNone(result["summary"]["lag_growth_rate"])

    def test_offset_regression_not_silently_clamped(self):
        self.after["partitions"][0]["committed"] = 800
        row = analyze(self.before, self.after)["partitions"][0]
        self.assertEqual(row["status"], "offset_regression")
        self.assertNotIn("eta_seconds", row)

    def test_topic_recreation_is_not_compared(self):
        self.after["partitions"][0]["topic_id"] = "new-uuid"
        self.assertEqual(analyze(self.before, self.after)["partitions"][0]["status"],
                         "topic_identity_changed_or_missing")

    def test_retention_gap_and_commit_beyond_end(self):
        for change, status in [({"start": 1060}, "commit_before_log_start"),
                               ({"committed": 1101}, "commit_beyond_end")]:
            with self.subTest(change=change):
                candidate = deepcopy(self.after)
                candidate["partitions"][0].update(change)
                self.assertEqual(analyze(self.before, candidate)["partitions"][0]["status"], status)

    def test_partition_changes_disable_aggregate(self):
        self.after["partitions"].append({"topic": "orders.created", "partition": 1, "end": 10, "committed": 0})
        result = analyze(self.before, self.after)
        self.assertFalse(result["summary"]["coverage_complete"])
        self.assertIsNone(result["summary"]["lag_after"])
        self.assertEqual(result["partitions"][1]["status"], "added_partition")

    def test_wrong_identity_or_timestamp_rejected(self):
        for key, value in [("cluster", "other"), ("group", "other"), ("timestamp", 100),
                           ("timestamp", float("nan"))]:
            with self.subTest(key=key, value=value):
                candidate = deepcopy(self.after)
                candidate[key] = value
                with self.assertRaises(ValueError):
                    analyze(self.before, candidate)

    def test_invalid_rows_rejected(self):
        for key, value in [("partition", True), ("end", -1), ("committed", 1.5), ("start", 9999)]:
            with self.subTest(key=key):
                candidate = deepcopy(self.after)
                candidate["partitions"][0][key] = value
                with self.assertRaises(ValueError):
                    analyze(self.before, candidate)
        self.after["partitions"].append(deepcopy(self.after["partitions"][0]))
        with self.assertRaises(ValueError):
            analyze(self.before, self.after)

    def test_no_topic_ids_discloses_limitation(self):
        for item in (self.before, self.after):
            item["partitions"][0].pop("topic_id")
        result = analyze(self.before, self.after)
        self.assertEqual(result["partitions"][0]["status"], "ok")
        self.assertTrue(any("recreation" in item for item in result["limitations"]))

    def test_cli_success_and_malformed_json(self):
        script = Path(__file__).with_name("analyze_lag.py")
        with tempfile.TemporaryDirectory() as directory:
            before, after = Path(directory) / "before.json", Path(directory) / "after.json"
            before.write_text(json.dumps(self.before))
            after.write_text(json.dumps(self.after))
            success = subprocess.run([sys.executable, str(script), str(before), str(after)], capture_output=True, text=True)
            self.assertEqual(success.returncode, 0, success.stderr)
            self.assertEqual(json.loads(success.stdout)["summary"]["lag_after"], 50)
            after.write_text("invalid json")
            failed = subprocess.run([sys.executable, str(script), str(before), str(after)], capture_output=True, text=True)
            self.assertEqual(failed.returncode, 2)
            self.assertIn("error:", failed.stderr)
            self.assertNotIn("Traceback", failed.stderr)


if __name__ == "__main__":
    unittest.main()
