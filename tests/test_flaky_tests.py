import csv
import tempfile
import unittest

from experiments.flaky_tests import load_results, rank_flaky


def write_csv(rows: list[list[str]]) -> str:
    handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
    writer = csv.writer(handle)
    for row in rows:
        writer.writerow(row)
    handle.close()
    return handle.name


class LoadResultsTests(unittest.TestCase):
    def test_groups_by_test(self):
        path = write_csv([
            ["test_id", "run_id", "status"],
            ["t_login", "r1", "passed"],
            ["t_login", "r2", "failed"],
            ["t_pay", "r1", "passed"],
        ])
        history = load_results(path)
        self.assertEqual(history["t_login"], ["passed", "failed"])
        self.assertEqual(history["t_pay"], ["passed"])

    def test_rejects_unknown_status(self):
        path = write_csv([
            ["test_id", "run_id", "status"],
            ["t_login", "r1", "skipped"],
        ])
        with self.assertRaises(ValueError):
            load_results(path)


class RankFlakyTests(unittest.TestCase):
    def test_ignores_stable_and_broken_tests(self):
        history = {
            "always_passes": ["passed"] * 10,
            "always_fails": ["failed"] * 10,
            "mostly_fails": ["failed"] * 4 + ["passed"],
            "coin_flip": ["passed", "failed"] * 5,
        }
        ranked = rank_flaky(history)
        self.assertEqual([t.test_id for t in ranked], ["coin_flip"])

    def test_max_rate_can_be_raised(self):
        history = {"mostly_fails": ["failed"] * 4 + ["passed"]}
        self.assertEqual(rank_flaky(history), [])
        self.assertEqual(len(rank_flaky(history, max_failure_rate=0.9)), 1)

    def test_worse_flakiness_ranks_first(self):
        history = {
            "rare": ["failed"] + ["passed"] * 9,
            "frequent": ["failed", "passed"] * 5,
        }
        ranked = rank_flaky(history)
        self.assertEqual(ranked[0].test_id, "frequent")
        self.assertGreater(ranked[0].score, ranked[1].score)

    def test_minimum_rate_filter(self):
        history = {"rare": ["failed"] + ["passed"] * 99}
        self.assertEqual(rank_flaky(history, min_failure_rate=0.02), [])
        self.assertEqual(len(rank_flaky(history, min_failure_rate=0.01)), 1)

    def test_rejects_out_of_range_threshold(self):
        with self.assertRaises(ValueError):
            rank_flaky({"t": ["passed", "failed"]}, min_failure_rate=1.0)
        with self.assertRaises(ValueError):
            rank_flaky({"t": ["passed", "failed"]}, min_failure_rate=0.4, max_failure_rate=0.2)


if __name__ == "__main__":
    unittest.main()
