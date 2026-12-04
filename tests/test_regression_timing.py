import csv
import tempfile
import unittest

from experiments.regression_timing import Run, compare, load_runs, summarise


def write_csv(rows: list[list[str]]) -> str:
    handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
    writer = csv.writer(handle)
    for row in rows:
        writer.writerow(row)
    handle.close()
    return handle.name


class LoadRunsTests(unittest.TestCase):
    def test_computes_duration_in_hours(self):
        path = write_csv([
            ["run_id", "started_at", "finished_at", "status"],
            ["R-1", "2026-03-01T08:00:00", "2026-03-01T20:00:00", "passed"],
            ["R-2", "2026-03-02T08:00:00", "2026-03-02T12:00:00", "cancelled"],
        ])
        runs = load_runs(path)
        self.assertEqual(len(runs), 1)
        self.assertAlmostEqual(runs[0].duration_hours, 12.0)

    def test_rejects_backwards_timestamps(self):
        path = write_csv([
            ["run_id", "started_at", "finished_at", "status"],
            ["R-1", "2026-03-01T20:00:00", "2026-03-01T08:00:00", "passed"],
        ])
        with self.assertRaises(ValueError) as ctx:
            load_runs(path)
        self.assertIn("finish precedes start", str(ctx.exception))


class SummaryTests(unittest.TestCase):
    def test_median_and_p90(self):
        runs = [Run(f"R-{i}", hours, "passed") for i, hours in enumerate([10, 20, 30, 40, 50])]
        result = summarise(runs)
        self.assertEqual(result["count"], 5)
        self.assertAlmostEqual(result["median_hours"], 30.0)
        self.assertAlmostEqual(result["p90_hours"], 50.0)
        self.assertAlmostEqual(result["max_hours"], 50.0)

    def test_empty_is_an_error(self):
        with self.assertRaises(ValueError):
            summarise([])


class CompareTests(unittest.TestCase):
    def test_reports_improvement_as_negative_change(self):
        before = [Run(f"B-{i}", 24.0, "passed") for i in range(3)]
        after = [Run(f"A-{i}", 8.0, "passed") for i in range(3)]
        result = compare(before, after)
        self.assertAlmostEqual(result["median_before"], 24.0)
        self.assertAlmostEqual(result["median_after"], 8.0)
        self.assertAlmostEqual(result["median_change"], -2 / 3)


if __name__ == "__main__":
    unittest.main()
