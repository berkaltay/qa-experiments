import csv
import tempfile
import unittest
from datetime import date
from pathlib import Path

from experiments.defect_escape import (
    Defect,
    escape_rate,
    escape_rate_by_month,
    load_defects,
)


def write_csv(rows: list[list[str]]) -> str:
    handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
    writer = csv.writer(handle)
    for row in rows:
        writer.writerow(row)
    handle.close()
    return handle.name


class LoadDefectsTests(unittest.TestCase):
    def test_parses_rows(self):
        path = write_csv([
            ["id", "severity", "found_stage", "found_on"],
            ["D-1", "major", "pre_release", "2026-01-05"],
            ["D-2", "minor", "POST_RELEASE", "2026-01-09"],
        ])
        defects = load_defects(path)
        self.assertEqual(len(defects), 2)
        self.assertEqual(defects[1].found_stage, "post_release")
        self.assertEqual(defects[1].found_on, date(2026, 1, 9))

    def test_rejects_unknown_stage(self):
        path = write_csv([
            ["id", "severity", "found_stage", "found_on"],
            ["D-1", "major", "in_the_wild", "2026-01-05"],
        ])
        with self.assertRaises(ValueError) as ctx:
            load_defects(path)
        self.assertIn("unknown found_stage", str(ctx.exception))

    def test_rejects_missing_columns(self):
        path = write_csv([["id", "severity"], ["D-1", "major"]])
        with self.assertRaises(ValueError) as ctx:
            load_defects(path)
        self.assertIn("missing columns", str(ctx.exception))


class EscapeRateTests(unittest.TestCase):
    def setUp(self):
        self.defects = [
            Defect("D-1", "major", "pre_release", date(2026, 1, 3)),
            Defect("D-2", "major", "post_release", date(2026, 1, 11)),
            Defect("D-3", "minor", "post_release", date(2026, 2, 2)),
            Defect("D-4", "minor", "pre_release", date(2026, 2, 20)),
        ]

    def test_overall_rate(self):
        self.assertAlmostEqual(escape_rate(self.defects), 0.5)

    def test_severity_filter(self):
        self.assertAlmostEqual(escape_rate(self.defects, {"minor"}), 0.5)
        self.assertAlmostEqual(escape_rate(self.defects, {"major"}), 0.5)

    def test_empty_selection_is_an_error(self):
        with self.assertRaises(ValueError):
            escape_rate(self.defects, {"blocker"})

    def test_by_month(self):
        by_month = escape_rate_by_month(self.defects)
        self.assertEqual(list(by_month), ["2026-01", "2026-02"])
        self.assertAlmostEqual(by_month["2026-01"], 0.5)
        self.assertAlmostEqual(by_month["2026-02"], 0.5)


if __name__ == "__main__":
    unittest.main()
