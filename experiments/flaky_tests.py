"""Flaky test ranking from run history.

Reads a CSV with columns: test_id,run_id,status
Status is "passed" or "failed". A test that always passes, or always fails, is
not flaky; it is either healthy or broken. Flaky means it does both.

The score ranks flakiness by how close the failure rate sits to 50%, because a
test that fails one run in two costs far more triage time than one that fails
one run in fifty. Two bands are excluded on purpose: below the minimum failure
rate (usually infrastructure noise, not the test) and above the maximum (a test
that fails more often than it passes is broken, not flaky, and wants a fix
rather than a retry budget).
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

PASSED = "passed"
FAILED = "failed"


@dataclass(frozen=True)
class FlakyTest:
    test_id: str
    runs: int
    failures: int
    failure_rate: float
    score: float


def load_results(path: str | Path) -> dict[str, list[str]]:
    history: dict[str, list[str]] = defaultdict(list)
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = {"test_id", "run_id", "status"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"missing columns: {', '.join(sorted(missing))}")
        for row in reader:
            status = (row["status"] or "").strip().lower()
            if status not in {PASSED, FAILED}:
                raise ValueError(f"test {row['test_id']}: unknown status {status!r}")
            history[row["test_id"].strip()].append(status)
    return dict(history)


def rank_flaky(
    history: dict[str, list[str]],
    min_failure_rate: float = 0.02,
    max_failure_rate: float = 0.5,
) -> list[FlakyTest]:
    """Flaky tests, worst first.

    A test needs at least one pass and one failure to be flaky, and its failure
    rate must sit between min_failure_rate and max_failure_rate. Score = failure
    rate weighted toward 50%: a 50/50 test scores 1.0, a 5% failure rate scores
    0.1. Tests above the maximum are broken rather than flaky and are skipped.
    """
    if not 0 <= min_failure_rate < 1:
        raise ValueError("min_failure_rate must be in [0, 1)")
    if not min_failure_rate < max_failure_rate <= 1:
        raise ValueError("max_failure_rate must be above min_failure_rate and at most 1")

    ranked: list[FlakyTest] = []
    for test_id, statuses in history.items():
        runs = len(statuses)
        failures = statuses.count(FAILED)
        if failures == 0 or failures == runs:
            continue
        rate = failures / runs
        if rate < min_failure_rate or rate > max_failure_rate:
            continue
        ranked.append(
            FlakyTest(
                test_id=test_id,
                runs=runs,
                failures=failures,
                failure_rate=rate,
                score=rate * (1 - rate) * 4,
            )
        )
    return sorted(ranked, key=lambda t: (-t.score, -t.failure_rate, t.test_id))


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Rank flaky tests from a result CSV.")
    parser.add_argument("csv", help="path to the results CSV")
    parser.add_argument("--min-rate", type=float, default=0.02, help="minimum failure rate to report")
    parser.add_argument("--max-rate", type=float, default=0.5, help="above this the test is broken, not flaky")
    args = parser.parse_args(argv)

    ranked = rank_flaky(load_results(args.csv), args.min_rate, args.max_rate)
    if not ranked:
        print("no flaky tests in this band")
        return 0
    print(f"{len(ranked)} flaky test(s), worst first:")
    for test in ranked:
        print(f"  {test.test_id}: {test.failures}/{test.runs} failed "
              f"({test.failure_rate:.1%}), score {test.score:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
