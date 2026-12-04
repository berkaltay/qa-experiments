# qa-experiments

Small, runnable experiments in quality engineering. Each module answers a question I keep having to answer at work, usually with a spreadsheet that nobody can audit six months later.

Everything is standard library Python and runs offline. The tests are the point: a metric that cannot tell you when it is wrong is worse than no metric.

## What is in here

| Experiment | Question it answers |
|---|---|
| [`defect_escape.py`](experiments/defect_escape.py) | What share of defects reached production, and how is that trending month by month? |
| [`regression_timing.py`](experiments/regression_timing.py) | Did the regression cycle actually get faster, or just the median? |
| [`flaky_tests.py`](experiments/flaky_tests.py) | Which tests are flaky, and which one costs the most triage time? |

## Run it

Python 3.11 or newer. No dependencies.

```sh
python -m unittest discover -s tests -t . -v

python -m experiments.defect_escape samples/defects.csv
python -m experiments.defect_escape samples/defects.csv --severity blocker --severity major
python -m experiments.regression_timing samples/runs_before.csv samples/runs_after.csv
python -m experiments.flaky_tests samples/results.csv
```

Sample output:

```text
$ python -m experiments.defect_escape samples/defects.csv
defects: 15
escape rate: 26.7%
  2026-01: 40.0%
  2026-02: 20.0%
  2026-03: 20.0%

$ python -m experiments.regression_timing samples/runs_before.csv samples/runs_after.csv
median: 44.50h -> 11.50h (-74%)
p90:    46.00h -> 13.00h (-72%)

$ python -m experiments.flaky_tests samples/results.csv
3 flaky test(s), worst first:
  t_checkout: 2/5 failed (40.0%), score 0.96
  t_login: 1/5 failed (20.0%), score 0.64
  t_statement: 1/5 failed (20.0%), score 0.64
```

## Design notes

- **Guard rails over convenience.** Unknown stages, unknown statuses, empty selections and backwards timestamps raise an error instead of quietly producing a number. Silently rounding a mistake into a percentage is how quality reporting loses credibility.
- **Percentiles as well as medians.** Cycle time improves at the median long before it improves at the p90, and the p90 is what delivery actually feels.
- **Rates, not counts.** Ranking flaky tests by failure count just finds the test that runs most often.

## What this is not

Personal experiments, not production tooling. No employer code, data or customer information is used anywhere in this repository. The sample CSVs are invented.

MIT licensed.
