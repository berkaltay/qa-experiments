"""Regression cycle timing: turn a list of test runs into a before/after comparison.

Reads a CSV with columns: run_id,started_at,finished_at,status
Timestamps are ISO 8601. Status is "passed", "failed" or anything else;
only runs whose status is in the accepted set are measured, so a cancelled
run does not flatter the numbers.

This is the small calculator behind a common QA argument: "regression used to
take two to three days and now takes one". It reports the median and the 90th
percentile, because the median hides the tail that actually hurts delivery.
"""

from __future__ import annotations

import csv
import statistics
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ACCEPTED_STATUSES = {"passed", "failed"}


@dataclass(frozen=True)
class Run:
    run_id: str
    duration_hours: float
    status: str


def load_runs(path: str | Path, accepted: set[str] | None = None) -> list[Run]:
    accepted = accepted or ACCEPTED_STATUSES
    runs: list[Run] = []
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = {"run_id", "started_at", "finished_at", "status"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"missing columns: {', '.join(sorted(missing))}")
        for row in reader:
            status = (row["status"] or "").strip().lower()
            started = datetime.fromisoformat(row["started_at"].strip())
            finished = datetime.fromisoformat(row["finished_at"].strip())
            if finished < started:
                raise ValueError(f"run {row['run_id']}: finish precedes start")
            hours = (finished - started).total_seconds() / 3600
            runs.append(Run(run_id=row["run_id"].strip(), duration_hours=hours, status=status))
    return [r for r in runs if r.status in accepted]


def summarise(runs: list[Run]) -> dict[str, float]:
    """Median and p90 duration in hours. Raises on an empty list."""
    if not runs:
        raise ValueError("no runs to summarise")
    durations = sorted(r.duration_hours for r in runs)
    index = min(len(durations) - 1, int(round(0.9 * (len(durations) - 1))))
    return {
        "count": float(len(durations)),
        "median_hours": statistics.median(durations),
        "p90_hours": durations[index],
        "max_hours": durations[-1],
    }


def compare(before: list[Run], after: list[Run]) -> dict[str, float]:
    """Percentage change in median and p90. Negative means faster after."""
    start = summarise(before)
    end = summarise(after)

    def change(old: float, new: float) -> float:
        if old == 0:
            raise ValueError("baseline is zero, cannot compute a percentage change")
        return (new - old) / old

    return {
        "median_before": start["median_hours"],
        "median_after": end["median_hours"],
        "median_change": change(start["median_hours"], end["median_hours"]),
        "p90_before": start["p90_hours"],
        "p90_after": end["p90_hours"],
        "p90_change": change(start["p90_hours"], end["p90_hours"]),
    }


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Compare regression cycle time across two run CSVs.")
    parser.add_argument("before", help="CSV of runs before the change")
    parser.add_argument("after", help="CSV of runs after the change")
    args = parser.parse_args(argv)

    result = compare(load_runs(args.before), load_runs(args.after))
    print(f"median: {result['median_before']:.2f}h -> {result['median_after']:.2f}h "
          f"({result['median_change']:+.0%})")
    print(f"p90:    {result['p90_before']:.2f}h -> {result['p90_after']:.2f}h "
          f"({result['p90_change']:+.0%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
