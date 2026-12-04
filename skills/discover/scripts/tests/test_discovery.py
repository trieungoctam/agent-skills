"""Tests for discovery.py. Run: python3 -m unittest discover -s scripts/tests"""
import csv
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import discovery as dv  # noqa: E402

EXAMPLES = os.path.join(os.path.dirname(__file__), "..", "..", "examples")


def write_csv(rows, header):
    fh = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
    w = csv.writer(fh)
    w.writerow(header)
    w.writerows(rows)
    fh.close()
    return fh.name


class Opportunity(unittest.TestCase):
    def test_score_and_band(self):
        self.assertEqual(dv.opportunity_score(8, 3), 13)
        self.assertEqual(dv.opportunity_score(6, 8), 6)
        self.assertEqual(dv.opportunity_band(9, 1, dv.opportunity_score(9, 1)), "extreme opportunity")
        self.assertEqual(dv.opportunity_band(6, 8, 6), "overserved")

    def test_pct_scale(self):
        path = write_csv([["Minimize time to find a past order", 85, 30], ["Minimize steps to reorder", 60, 70]],
                         ["outcome", "importance", "satisfaction"])
        res = dv.opportunity_table(path, "pct")
        self.assertEqual(res[0]["outcome"], "Minimize time to find a past order")
        self.assertAlmostEqual(res[0]["score"], 14.0)

    def test_out_of_range_is_bad_input(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = dv.main(["opportunity", write_csv([["Too high", 120, 30]], ["outcome", "importance", "satisfaction"]),
                            "--scale", "pct"])
        self.assertEqual(code, 64)
        self.assertIn("out of range", err.getvalue())


class Segments(unittest.TestCase):
    def test_flags_abnormal(self):
        path = write_csv([["platform", "ios", 10_000, 500], ["platform", "android", 10_000, 300],
                          ["platform", "web", 10_000, 410]], ["dimension", "segment", "users", "successes"])
        flagged = {d["segment"] for d in dv.segment_scan(path) if d["abnormal"]}
        self.assertIn("ios", flagged)
        self.assertIn("android", flagged)

    def test_holm_within_dimension(self):
        _, adjusted = dv.holm([0.01, 0.04, 0.03])
        self.assertEqual([round(p, 4) for p in adjusted], [0.03, 0.06, 0.06])

    def test_example_cli_json(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = dv.main(["--json", "segments", os.path.join(EXAMPLES, "segments.csv")])
        self.assertEqual(code, 0)
        rows = json.loads(buf.getvalue())
        abnormal = {(r["dimension"], r["segment"]) for r in rows if r["abnormal"]}
        self.assertEqual(abnormal, {("channel", "organic"), ("channel", "paid"),
                                    ("platform", "ios"), ("platform", "android")})

    def test_rejects_impossible_counts(self):
        path = write_csv([["platform", "ios", 10, 11]], ["dimension", "segment", "users", "successes"])
        with self.assertRaises(ValueError):
            dv.segment_scan(path)


if __name__ == "__main__":
    unittest.main()
