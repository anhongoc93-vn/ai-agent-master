#!/usr/bin/env python3
"""Compare two offline Kafka offset snapshots. Python stdlib; no cluster I/O."""

import argparse
import json
import math
from pathlib import Path
import sys


def integer(value, label):
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a nonnegative integer")
    return value


def validate(snapshot):
    if not isinstance(snapshot, dict):
        raise ValueError("snapshot must be an object")
    for key in ("cluster", "group"):
        if not isinstance(snapshot.get(key), str) or not snapshot[key].strip():
            raise ValueError(f"{key} must be a nonempty string")
    timestamp = snapshot.get("timestamp")
    if type(timestamp) not in (int, float) or not math.isfinite(timestamp):
        raise ValueError("timestamp must be finite epoch seconds")
    rows = snapshot.get("partitions")
    if not isinstance(rows, list) or not rows:
        raise ValueError("partitions must be a nonempty list")
    indexed = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("partition row must be an object")
        topic = row.get("topic")
        if not isinstance(topic, str) or not topic.strip():
            raise ValueError("topic must be a nonempty string")
        partition = integer(row.get("partition"), "partition")
        end = integer(row.get("end"), "end")
        if "start" in row:
            if integer(row["start"], "start") > end:
                raise ValueError("start must not exceed end")
        if "committed" not in row:
            raise ValueError("committed must be present (null if unknown)")
        if row["committed"] is not None:
            integer(row["committed"], "committed")
        if "topic_id" in row:
            if not isinstance(row["topic_id"], str) or not row["topic_id"].strip():
                raise ValueError("topic_id must be a nonempty string when provided")
        key = (topic, partition)
        if key in indexed:
            raise ValueError(f"duplicate partition: {topic}/{partition}")
        indexed[key] = row
    return indexed


def discontinuity(old, new):
    if old.get("topic_id") != new.get("topic_id"):
        return "topic_identity_changed_or_missing"
    if old["committed"] is None or new["committed"] is None:
        return "missing_commit"
    for row in (old, new):
        if row["committed"] > row["end"]:
            return "commit_beyond_end"
        if "start" in row and row["committed"] < row["start"]:
            return "commit_before_log_start"
    if new["end"] < old["end"] or new["committed"] < old["committed"]:
        return "offset_regression"
    if "start" in old and "start" in new and new["start"] < old["start"]:
        return "log_start_regression"
    return None


def analyze(before, after):
    old_rows, new_rows = validate(before), validate(after)
    if (before["cluster"], before["group"]) != (after["cluster"], after["group"]):
        raise ValueError("snapshots must use the same cluster and group")
    elapsed = after["timestamp"] - before["timestamp"]
    if elapsed <= 0 or not math.isfinite(elapsed):
        raise ValueError("after timestamp must be later than before")
    warnings = ["Offset rates measure commit progress, not business records or processing completion.",
                "Per-partition ETA assumes stationary append/commit rates; no aggregate ETA is inferred."]
    if set(old_rows) != set(new_rows):
        warnings.append("Partition coverage changed; aggregate metrics are unavailable.")
    if any("topic_id" not in row for row in [*old_rows.values(), *new_rows.values()]):
        warnings.append("Missing topic IDs: topic recreation cannot always be detected.")
    results = []
    for topic, partition in sorted(old_rows.keys() | new_rows.keys()):
        key = (topic, partition)
        row = {"topic": topic, "partition": partition}
        old, new = old_rows.get(key), new_rows.get(key)
        if old is None or new is None:
            row["status"] = "added_partition" if old is None else "removed_partition"
        else:
            issue = discontinuity(old, new)
            if issue:
                row["status"] = issue
            else:
                lag_before = old["end"] - old["committed"]
                lag_after = new["end"] - new["committed"]
                append_rate = (new["end"] - old["end"]) / elapsed
                commit_rate = (new["committed"] - old["committed"]) / elapsed
                drain = commit_rate - append_rate
                row.update(status="ok", lag_before=lag_before, lag_after=lag_after,
                           append_rate=append_rate, commit_rate=commit_rate,
                           lag_growth_rate=(lag_after - lag_before) / elapsed,
                           eta_seconds=lag_after / drain if drain > 0 else None)
        results.append(row)
    complete = all(row["status"] == "ok" for row in results)
    summary = {"coverage_complete": complete, "partitions_compared": len(results)}
    for metric in ("lag_before", "lag_after", "append_rate", "commit_rate", "lag_growth_rate"):
        summary[metric] = sum(row[metric] for row in results) if complete else None
    return {"cluster": before["cluster"], "group": before["group"], "elapsed_seconds": elapsed,
            "units": "offset units and offset units/second", "summary": summary,
            "partitions": results, "limitations": warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        result = analyze(json.loads(args.before.read_text()), json.loads(args.after.read_text()))
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, OverflowError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
