"""Defect escape rate: the share of defects that survived to production.

Reads a CSV with columns: id,severity,found_stage,found_on
`found_stage` is either "pre_release" or "post_release".
`severity` is free text (blocker, major, minor, ...); the optional filter
lets you count only the severities you care about.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path

PRE_RELEASE = "pre_release"
POST_RELEASE = "post_release"
VALID_STAGES = {PRE_RELEASE, POST_RELEASE}


@dataclass(frozen=True)
class Defect:
    id: str
    severity: str
    found_stage: str
    found_on: date


def load_defects(path: str | Path) -> list[Defect]:
    """Parse the CSV, raising ValueError on anything that would skew a metric."""
    defects: list[Defect] = []
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = {"id", "severity", "found_stage", "found_on"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"missing columns: {', '.join(sorted(missing))}")
        for row in reader:
            stage = (row["found_stage"] or "").strip().lower()
            if stage not in VALID_STAGES:
                raise ValueError(f"defect {row['id']}: unknown found_stage {stage!r}")
            defects.append(
                Defect(
                    id=row["id"].strip(),
                    severity=(row["severity"] or "").strip().lower(),
                    found_stage=stage,
                    found_on=date.fromisoformat(row["found_on"].strip()),
                )
            )
    return defects


def escape_rate(defects: list[Defect], severities: set[str] | None = None) -> float:
    """post_release / total, as a fraction. Zero defects returns 0.0.

    Raises ValueError on an empty selection so a typo in the severity filter
    cannot silently report a perfect 0%.
    """
    selected = [d for d in defects if severities is None or d.severity in severities]
    if not selected:
        raise ValueError("no defects matched: check the severity filter")
    escaped = sum(1 for d in selected if d.found_stage == POST_RELEASE)
    return escaped / len(selected)


def escape_rate_by_month(defects: list[Defect]) -> dict[str, float]:
    """Escape rate per calendar month, keyed YYYY-MM. Months with no defects are skipped."""
    months: dict[str, list[Defect]] = {}
    for defect in defects:
        months.setdefault(defect.found_on.strftime("%Y-%m"), []).append(defect)
    return {month: escape_rate(group) for month, group in sorted(months.items())}


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Report defect escape rate for a defect CSV.")
    parser.add_argument("csv", help="path to the defect CSV")
    parser.add_argument("--severity", action="append", help="count only this severity (repeatable)")
    args = parser.parse_args(argv)

    defects = load_defects(args.csv)
    severities = set(args.severity) if args.severity else None
    overall = escape_rate(defects, severities)
    print(f"defects: {len(defects)}")
    print(f"escape rate: {overall:.1%}")
    for month, rate in escape_rate_by_month(defects).items():
        print(f"  {month}: {rate:.1%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
