"""Independent checks for source integrity, forecast timing and budget feasibility."""

from contextlib import closing
from dataclasses import replace
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

import numpy as np
import pandas as pd

from budget import Assumptions, allocate, bundle, paths, scenarios
from export import printable, resource_table
from planning import ROOT, REGIONS, MODELS, build_db, clean, evaluate, forecast, study


class Records(unittest.TestCase):
    def setUp(self):
        self.annual = pd.read_csv(ROOT / "government_schools.csv", dtype=str)
        self.districts = pd.read_csv(ROOT / "ap_districts.csv", dtype=str)

    def test_normalization_is_non_destructive(self):
        self.annual.loc[0, "schools"] = " 44,907 "
        annual, districts = clean(self.annual.iloc[::-1], self.districts)
        self.assertEqual(annual.loc[0, "schools"], 44907)
        self.assertEqual(self.annual.loc[0, "schools"], " 44,907 ")
        self.assertEqual(districts["2024-25"].sum(), 3643083)

    def test_reject_bad_inputs(self):
        for field, value in [("year", "2016-17"), ("girls", "1"), ("schools", "0"),
                             ("region", " "), ("school_page", "2"), ("boys", None),
                             ("schools", "4,49,07"), ("schools", "99999999")]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                bad = self.annual.copy()
                bad.loc[0, field] = value
                clean(bad, self.districts)

    def test_district_reconciliation(self):
        for field, value in [("district", "anANTAPUR"), ("2023-24", "129496")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                bad = self.districts.copy()
                bad.loc[0, field] = value
                clean(self.annual, bad)

    def test_sql_window_and_constraints(self):
        with closing(build_db()) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM history WHERE growth IS NULL").fetchone(), (2,))
            self.assertEqual(db.execute("SELECT SUM(change) FROM district_changes").fetchone(), (-407033,))
            self.assertAlmostEqual(db.execute(
                "SELECT growth FROM history WHERE region=? AND year=?",
                (REGIONS[0], "2024-25")).fetchone()[0], -407033/4050116)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE annual SET girls = 0")


class Models(unittest.TestCase):
    def test_snapshot_reproduces(self):
        saved = json.loads((ROOT / "results.json").read_text())
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "panel.db"
            computed = study(path)
            with self.assertRaises(FileExistsError):
                study(path)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM annual").fetchone()[0], 20)
        for region, result in computed.items():
            original = saved[region]
            for key in ["sources", "history", "districts", "selected", "future", "holdout_actual"]:
                self.assertEqual(original.get(key), result.get(key))
            for key in ["validation", "scores", "projections"]:
                pd.testing.assert_frame_equal(pd.DataFrame(original[key]), pd.DataFrame(result[key]),
                                              rtol=1e-10, atol=1e-6)

    def test_known_series(self):
        forecasts = forecast([10, 20, 30, 40], 3)
        for name, expected in zip(MODELS, [[40]*3, [30]*3, [50, 60, 70], [31.25]*3]):
            np.testing.assert_allclose(forecasts[name], expected)
        for bad in [[1, 2, 3], [1, 2, 3, np.nan], [1, 2, 3, -1]]:
            with self.assertRaises(ValueError):
                forecast(bad)

    def test_holdout_is_excluded_from_selection(self):
        with closing(build_db()) as db:
            history = pd.read_sql_query("SELECT * FROM annual WHERE region=? ORDER BY year",
                                        db, params=(REGIONS[0],))
        result = evaluate(history)
        self.assertEqual(result["selected"], "Last value")
        self.assertEqual(result["scores"][0]["mae"], 289051)
        self.assertEqual(result["scores"][0]["holdout_error"], 407033)
        self.assertEqual([f["Last value"] for f in result["validation"]], history.enrollment[3:8].tolist())
        history.loc[9, "enrollment"] = 1
        changed = evaluate(history)
        for key in ["validation", "selected"]:
            self.assertEqual(result[key], changed[key])
        for old, new in zip(result["scores"], changed["scores"]):
            self.assertEqual(old["holdout_prediction"], new["holdout_prediction"])
        self.assertNotEqual(changed["projections"], result["projections"])


class Budget(unittest.TestCase):
    def setUp(self):
        self.series = json.loads((ROOT / "results.json").read_text())[REGIONS[0]]
        self.a = Assumptions()

    def test_ceiling_and_step_cost(self):
        self.assertEqual(bundle(980, self.a)["total_inr"], 4400000)
        self.assertEqual(bundle(981, self.a)["total_inr"], 4581000)
        self.assertEqual(bundle(1000, self.a)["new_teachers"], 7)
        self.assertEqual(allocate(1000, replace(self.a, cap=5080000))["uncovered"], 0)

    def test_solver_matches_exhaustive_search(self):
        for cap in [0, 999, 1000, 12000, 602100, 685999, 1800000]:
            with self.subTest(cap=cap):
                a = replace(self.a, cap=cap, existing_rooms=1, existing_teachers=1,
                            room_size=7, teacher_load=8)
                possible = [n for n in range(31) if bundle(n, a)["total_inr"] <= cap]
                optimum = allocate(30, a)
                self.assertEqual(optimum["funded"]["learners"], max(possible))
                self.assertEqual(optimum["balance_inr"] + optimum["funded"]["total_inr"], cap)

    def test_paths_and_downloads(self):
        self.assertEqual(paths(self.series)[0]["High growth"], 1030)
        cases = scenarios(self.series)
        df = resource_table(cases)
        self.assertEqual(df.required_learners.tolist(), [913, 1000, 1093])
        self.assertEqual(df.funded_learners.tolist(), [913, 980, 980])
        self.assertEqual(df.shortfall_inr.tolist(), [0, 580000, 2653000])
        report = printable(self.series, self.a, cases)
        for term in ["2027-28", "Andhra Pradesh", "4,500,000", "580000", "407,033"]:
            self.assertIn(term, report)
        self.assertNotIn("<script", report)

    def test_invalid_parameters(self):
        for options in [dict(cohort=True), dict(room_size=0), dict(cap=-1), dict(horizon=4)]:
            with self.assertRaises(ValueError):
                Assumptions(**options)
        with self.assertRaises(ValueError):
            paths(self.series, model="missing")


if __name__ == "__main__":
    unittest.main()
