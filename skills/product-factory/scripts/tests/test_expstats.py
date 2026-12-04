"""Pin expstats against published numbers. Run: python3 -m unittest discover -s scripts/tests"""
import csv
import io
import json
import math
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import expstats as ex  # noqa: E402


def write_csv(rows, header):
    fh = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
    w = csv.writer(fh)
    w.writerow(header)
    w.writerows(rows)
    fh.close()
    return fh.name


SNAP_HEADER = ["metric", "role", "kind", "arm", "n", "sum", "sum_sq", "direction"]


class PublishedNumbers(unittest.TestCase):
    """Values from dev.to 'A/B Testing Statistics in Python' (Nov 2026) and Kohavi's GrowthBook webinar (Jul 2026)."""

    def test_sample_size_textbook(self):
        self.assertEqual(ex.sample_size_proportion(0.05, 0.055), 31_234)

    def test_sample_size_mde_table(self):
        self.assertEqual(ex.sample_size_proportion(0.05, 0.05 * 1.05), 122_124)
        self.assertEqual(ex.sample_size_proportion(0.05, 0.05 * 1.20), 8_158)

    def test_ztest_matches_published(self):
        c = ex.compare("conv", "proportion", "increase", ex.ArmStat(31_234, 1557), "b", ex.ArmStat(31_234, 1678))
        self.assertAlmostEqual(c.z, 2.185, places=3)
        self.assertAlmostEqual(c.p_two_sided, 0.0289, places=4)
        self.assertAlmostEqual(c.ci_low * 100, 0.040, places=3)
        self.assertAlmostEqual(c.ci_high * 100, 0.735, places=3)

    def test_srm_flags_bug_and_passes_clean(self):
        chi2, p, _ = ex.srm_check([100_083, 92_443])
        self.assertAlmostEqual(chi2, 303.18, places=2)
        self.assertLess(p, 1e-60)
        chi2, p, _ = ex.srm_check([100_083, 99_917])
        self.assertAlmostEqual(chi2, 0.14, places=2)
        self.assertAlmostEqual(p, 0.710, places=3)

    def test_srm_kohavi_example(self):
        # 176 vs 124 on a 50/50 design: p about 0.003
        _, p, _ = ex.srm_check([176, 124])
        self.assertAlmostEqual(p, 0.0027, places=4)

    def test_false_positive_risk(self):
        self.assertAlmostEqual(ex.false_positive_risk(0.05, 0.8, 0.10), 0.22, places=2)
        self.assertAlmostEqual(ex.false_positive_risk(0.10, 0.8, 0.10), 0.36, places=2)


class Maths(unittest.TestCase):
    def test_chi_square_sf_df1_matches_normal(self):
        for x in (0.1, 1.0, 3.84, 10.0, 50.0):
            expected = 2 * (1 - ex.STD_NORMAL.cdf(math.sqrt(x)))
            self.assertAlmostEqual(ex.chi_square_sf(x, 1), expected, places=10)

    def test_chi_square_sf_df2_closed_form(self):
        for x in (0.5, 2.0, 9.0):
            self.assertAlmostEqual(ex.chi_square_sf(x, 2), math.exp(-x / 2), places=12)

    def test_sample_size_mean(self):
        self.assertEqual(ex.sample_size_mean(1.0, 0.1), 1570)

    def test_mde_inverts_sample_size(self):
        m = ex.mde_proportion(0.05, 31_234)
        self.assertAlmostEqual(m, 0.10, places=3)
        self.assertGreater(ex.mde_proportion(0.05, 10), 5)  # tiny samples only see absurd lifts
        self.assertEqual(ex.mde_proportion(0.05, 2), float("inf"))

    def test_holm(self):
        rej, adj = ex.holm([0.01, 0.04, 0.03, 0.005], 0.05)
        self.assertEqual(rej, [True, False, False, True])
        self.assertAlmostEqual(adj[3], 0.02)
        self.assertAlmostEqual(adj[0], 0.03)
        self.assertAlmostEqual(adj[1], 0.06)

    def test_run_days_whole_weeks(self):
        self.assertEqual(ex.run_days(31_234, 2, 5_000), (13, 14))

    def test_opportunity(self):
        self.assertEqual(ex.opportunity_score(8, 3), 13)
        self.assertEqual(ex.opportunity_score(6, 8), 6)
        self.assertEqual(ex.opportunity_band(9, 1, ex.opportunity_score(9, 1)), "extreme opportunity")
        self.assertEqual(ex.opportunity_band(6, 8, 6), "overserved")


class Stations(unittest.TestCase):
    def snapshot(self, variant_conv=1678, refunds_variant=300, assigned=None):
        rows = [
            ["checkout_conversion", "primary", "proportion", "control", 31_234, 1557, "", "increase"],
            ["checkout_conversion", "primary", "proportion", "variant", 31_234, variant_conv, "", "increase"],
            ["refund_rate", "guardrail", "proportion", "control", 31_234, 300, "", "decrease"],
            ["refund_rate", "guardrail", "proportion", "variant", 31_234, refunds_variant, "", "decrease"],
            ["revenue", "secondary", "mean", "control", 31_234, 31_234 * 20.0, 31_234 * (20.0 ** 2 + 900), "increase"],
            ["revenue", "secondary", "mean", "variant", 31_234, 31_234 * 20.5, 31_234 * (20.5 ** 2 + 900), "increase"],
        ]
        return ex.load_snapshot(write_csv(rows, SNAP_HEADER))

    def test_monitor_normal_keeps_primary_blind(self):
        r = ex.monitor(self.snapshot(), {"control": 31_234, "variant": 31_234}, "control", 7, 31_234)
        self.assertEqual(r["recommended_case"], 1)
        self.assertEqual(r["primary"], [])
        self.assertTrue(r["ready_for_decision"])

    def test_monitor_guardrail_harm_is_case_4(self):
        r = ex.monitor(self.snapshot(refunds_variant=420), {"control": 31_234, "variant": 31_234}, "control", 3, 31_234)
        self.assertEqual(r["recommended_case"], 4)

    def test_monitor_srm_is_case_3(self):
        r = ex.monitor(self.snapshot(), {"control": 100_083, "variant": 92_443}, "control", 3, None)
        self.assertEqual(r["recommended_case"], 3)

    def test_monitor_missing_arm_is_case_2(self):
        rows = [["conv", "primary", "proportion", "control", 1000, 50, "", "increase"],
                ["conv", "primary", "proportion", "variant", 1000, 55, "", "increase"],
                ["errors", "guardrail", "proportion", "control", 1000, 5, "", "decrease"]]
        m = ex.load_snapshot(write_csv(rows, SNAP_HEADER))
        r = ex.monitor(m, {"control": 1000, "variant": 1000}, "control", 1, None)
        self.assertEqual(r["recommended_case"], 2)

    def test_readout_winner(self):
        r = ex.readout(self.snapshot(), {"control": 31_234, "variant": 31_234}, "control", 0.05, 0.8, 0.10, 31_234)
        self.assertEqual(r["recommended_case"], "1.1")
        self.assertTrue(r["primary"][0]["winner"])
        self.assertTrue(r["primary"][0]["twyman_flag"])  # +7.8% relative is above 5%
        self.assertAlmostEqual(r["false_positive_risk"], 0.22, places=2)

    def test_readout_null(self):
        r = ex.readout(self.snapshot(variant_conv=1570), {"control": 31_234, "variant": 31_234}, "control",
                       0.05, 0.8, 0.10, 31_234)
        self.assertEqual(r["recommended_case"], "2")
        self.assertIsNone(r["false_positive_risk"])

    def test_readout_winner_with_harmed_guardrail(self):
        r = ex.readout(self.snapshot(refunds_variant=420), {"control": 31_234, "variant": 31_234}, "control",
                       0.05, 0.8, 0.10, 31_234)
        self.assertEqual(r["recommended_case"], "2")
        self.assertIn("guardrail", r["recommendation"])

    def test_readout_srm_invalidates(self):
        r = ex.readout(self.snapshot(), {"control": 100_083, "variant": 92_443}, "control", 0.05, 0.8, 0.10, 31_234)
        self.assertEqual(r["recommended_case"], "invalid")

    def test_readout_two_close_winners_is_1_2(self):
        rows = [["conv", "primary", "proportion", "control", 30_000, 1500, "", "increase"],
                ["conv", "primary", "proportion", "b", 30_000, 1680, "", "increase"],
                ["conv", "primary", "proportion", "c", 30_000, 1690, "", "increase"]]
        m = ex.load_snapshot(write_csv(rows, SNAP_HEADER))
        r = ex.readout(m, {"control": 30_000, "b": 30_000, "c": 30_000}, "control", 0.05, 0.8, 0.10, 30_000)
        self.assertEqual(r["recommended_case"], "1.2")

    def test_snapshot_rejects_two_primaries(self):
        rows = [["a", "primary", "proportion", "control", 10, 1, "", ""],
                ["b", "primary", "proportion", "control", 10, 1, "", ""]]
        with self.assertRaises(ValueError):
            ex.load_snapshot(write_csv(rows, SNAP_HEADER))

    def test_segments_flags_abnormal(self):
        path = write_csv([["platform", "ios", 10_000, 500], ["platform", "android", 10_000, 300],
                          ["platform", "web", 10_000, 410]], ["dimension", "segment", "users", "successes"])
        res = ex.segment_scan(path)
        flagged = {d["segment"] for d in res if d["abnormal"]}
        self.assertIn("ios", flagged)
        self.assertIn("android", flagged)

    def test_opportunity_pct_scale(self):
        path = write_csv([["Minimize time to find a past order", 85, 30], ["Minimize steps to reorder", 60, 70]],
                         ["outcome", "importance", "satisfaction"])
        res = ex.opportunity_table(path, "pct")
        self.assertEqual(res[0]["outcome"], "Minimize time to find a past order")
        self.assertAlmostEqual(res[0]["score"], 14.0)

    def test_cli_size_json(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = ex.main(["--json", "size", "--baseline", "0.05", "--mde-rel", "0.10", "--daily-eligible", "5000"])
        self.assertEqual(code, 0)
        out = json.loads(buf.getvalue())
        self.assertEqual(out["n_per_arm"], 31_234)
        self.assertEqual(out["days_whole_weeks"], 14)

    def test_cli_monitor_exit_codes(self):
        snap = write_csv([["conv", "primary", "proportion", "control", 31_234, 1557, "", "increase"],
                          ["conv", "primary", "proportion", "variant", 31_234, 1678, "", "increase"],
                          ["refunds", "guardrail", "proportion", "control", 31_234, 300, "", "decrease"],
                          ["refunds", "guardrail", "proportion", "variant", 31_234, 420, "", "decrease"]], SNAP_HEADER)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(ex.main(["monitor", snap, "--assigned", "control=31234,variant=31234", "--day", "3"]), 14)
            self.assertEqual(ex.main(["monitor", snap, "--assigned", "control=100083,variant=92443", "--day", "3"]), 14)

    def test_readout_warns_winners_curse(self):
        r = ex.readout(Stations.snapshot(self), {"control": 31_234, "variant": 31_234}, "control", 0.05, 0.8, 0.10, 31_234)
        self.assertIn("winner's curse", ex.format_readout(r))

    def test_cli_srm_exit_code(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(ex.main(["srm", "--counts", "control=100083,variant=92443"]), 1)
            self.assertEqual(ex.main(["srm", "--counts", "control=100083,variant=99917"]), 0)


def snap(rows):
    return ex.load_snapshot(write_csv(rows, SNAP_HEADER))


def conv(arms):
    return [["conv", "primary", "proportion", a, n, k, "", "increase"] for a, n, k in arms]


class ReviewFindings(unittest.TestCase):
    """Regression tests for the cross-model review of 2026-12-04."""

    def test_no_decision_before_planned_sample(self):
        m = snap(conv([("control", 10_000, 500), ("variant", 10_000, 600)]))
        r = ex.readout(m, {"control": 10_000, "variant": 10_000}, "control", 0.05, 0.8, 0.1, 20_000)
        self.assertEqual(r["recommended_case"], "continue")
        r = ex.readout(m, {"control": 10_000, "variant": 10_000}, "control", 0.05, 0.8, 0.1, 20_000, z_boundary=4.05)
        self.assertEqual(r["recommended_case"], "continue")  # z = 3.10 has not crossed the first look's boundary
        r = ex.readout(m, {"control": 10_000, "variant": 10_000}, "control", 0.05, 0.8, 0.1, 20_000, z_boundary=2.86)
        self.assertEqual(r["recommended_case"], "1.1")

    def test_missing_arm_row_is_refused(self):
        m = snap(conv([("control", 10_000, 500), ("b", 10_000, 570)]))
        with self.assertRaises(ValueError):
            ex.readout(m, {"control": 10_000, "b": 10_000, "c": 10_000}, "control", 0.05, 0.8, 0.1, 10_000)

    def test_sparse_events_block_decision(self):
        m = snap(conv([("control", 10_000, 1), ("variant", 10_000, 7)]))
        r = ex.readout(m, {"control": 10_000, "variant": 10_000}, "control", 0.05, 0.8, 0.1, 10_000)
        self.assertEqual(r["recommended_case"], "insufficient")

    def test_guardrail_limit_and_per_arm_veto(self):
        rows = conv([("control", 10_000, 500), ("b", 10_000, 620), ("c", 10_000, 500)]) + [
            ["refunds", "guardrail", "proportion", "control", 10_000, 100, "", "decrease"],
            ["refunds", "guardrail", "proportion", "b", 10_000, 100, "", "decrease"],
            ["refunds", "guardrail", "proportion", "c", 10_000, 130, "", "decrease"]]
        assigned = {"control": 10_000, "b": 10_000, "c": 10_000}
        r = ex.readout(snap(rows), assigned, "control", 0.05, 0.8, 0.1, 10_000, limits={"refunds": 0.10})
        self.assertEqual(r["recommended_case"], "1.1")  # harm in c does not veto b
        mon = ex.monitor(snap(rows), assigned, "control", 3, 10_000, limits={"refunds": 0.10})
        self.assertEqual(mon["recommended_case"], 4)

    def test_significant_loss_is_not_called_null(self):
        m = snap(conv([("control", 10_000, 600), ("variant", 10_000, 500)]))
        r = ex.readout(m, {"control": 10_000, "variant": 10_000}, "control", 0.05, 0.8, 0.1, 10_000)
        self.assertEqual(r["recommended_case"], "2")
        self.assertIn("worse", r["recommendation"])
        self.assertNotIn("inconclusive", ex.format_readout(r))

    def test_several_winners_go_to_1_2_without_data_driven_pick(self):
        m = snap(conv([("control", 10_000, 500), ("b", 10_000, 600), ("c", 10_000, 675), ("d", 10_000, 500)]))
        r = ex.readout(m, {"control": 10_000, "b": 10_000, "c": 10_000, "d": 10_000}, "control", 0.05, 0.8, 0.1, 10_000)
        self.assertEqual(r["recommended_case"], "1.2")

    def test_alpha_from_plan_changes_ci_label(self):
        m = snap(conv([("control", 10_000, 500), ("variant", 10_000, 570)]))
        r = ex.readout(m, {"control": 10_000, "variant": 10_000}, "control", 0.01, 0.8, 0.1, 10_000)
        self.assertEqual(r["recommended_case"], "2")
        self.assertIn("99% CI", ex.format_readout(r))

    def test_zero_variance_guardrail_is_flagged(self):
        rows = conv([("control", 10_000, 500), ("variant", 10_000, 500)]) + [
            ["latency", "guardrail", "mean", "control", 100, 100 * 100, 100 * 100 ** 2, "decrease"],
            ["latency", "guardrail", "mean", "variant", 100, 100 * 200, 100 * 200 ** 2, "decrease"]]
        mon = ex.monitor(snap(rows), {"control": 10_000, "variant": 10_000}, "control", 1, None)
        self.assertEqual(mon["recommended_case"], 4)

    def test_zero_baseline_does_not_crash(self):
        m = snap(conv([("control", 10_000, 0), ("variant", 10_000, 0)]))
        r = ex.readout(m, {"control": 10_000, "variant": 10_000}, "control", 0.05, 0.8, 0.1, 10_000)
        self.assertEqual(r["recommended_case"], "insufficient")
        ex.format_readout(r)

    def test_duplicate_rows_and_fractional_n_rejected(self):
        with self.assertRaises(ValueError):
            snap(conv([("control", 100, 5), ("control", 100, 6)]))
        with self.assertRaises(ValueError):
            snap(conv([("control", 100.5, 5)]))

    def test_srm_tiny_expected_not_assessable(self):
        _, _, ok = ex.srm_check([19, 1], [999, 1])
        self.assertFalse(ok)
        with self.assertRaises(ValueError):
            ex._srm_section({"control": 10, "variant": 10}, {"control": 1, "variannt": 1})

    def test_mde_decrease_direction(self):
        self.assertLess(ex.mde_proportion(0.95, 100, direction="decrease"), 0.2)
        self.assertEqual(ex.mde_proportion(0.95, 100), float("inf"))

    def test_multi_arm_sizing_splits_alpha(self):
        self.assertEqual(ex.sample_size_proportion(0.05, 0.055, ex.decision_alpha(0.05, 4)), 41_661)
        self.assertEqual(ex.run_days(1000, 2, 100, split=[90, 10]), (100, 105))

    def test_prior_from_win_rate(self):
        prior = ex.prior_from_win_rate(0.04)
        self.assertAlmostEqual(prior, 0.0194, places=4)
        self.assertAlmostEqual(ex.false_positive_risk(0.05, 0.8, prior), 0.613, places=3)


if __name__ == "__main__":
    unittest.main()
