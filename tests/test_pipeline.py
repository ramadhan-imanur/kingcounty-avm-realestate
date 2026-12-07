"""Unit & regression tests untuk data pipeline, IAAO metrics, K-Means, dan parity web payload."""

import json
import unittest
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


class TestDataAndModelPipeline(unittest.TestCase):
    def test_clean_dataset_schema_and_zipcodes(self):
        df = pd.read_csv(ROOT / "data/processed/king_county_clean.csv", dtype={"ZipCode": str}, low_memory=False)
        self.assertEqual(len(df), 22748)
        self.assertEqual(int(df.isna().sum().sum()), 0)
        self.assertGreaterEqual(float(df["SalePrice"].min()), 50000.0)
        invalid_zips = df[~df["ZipCode"].str.match(r"^\d{5}$", na=False)]
        self.assertEqual(len(invalid_zips), 0, f"Invalid ZipCodes found: {invalid_zips['ZipCode'].unique()[:5]}")

    def test_model_metadata_and_iaao_cv(self):
        meta = json.loads((ROOT / "models/model_metadata.json").read_text(encoding="utf-8"))
        best = meta["metrics_regression"][meta["model_name"]]
        self.assertGreaterEqual(best["R2_log"], 0.88)
        self.assertLessEqual(best["MAPE"], 14.0)
        iaao = meta["iaao_metrics"]
        self.assertTrue(iaao["iaao_ratio_pass"])
        self.assertTrue(iaao["iaao_cod_pass"])
        self.assertLessEqual(iaao["cod_pct"], 15.0)
        cv = meta["cross_validation"]
        self.assertGreaterEqual(cv["stratified_5fold_r2_mean"], 0.87)
        self.assertGreaterEqual(cv["spatial_group_5fold_r2_mean"], 0.83)

    def test_web_payload_parity(self):
        meta = json.loads((ROOT / "models/model_metadata.json").read_text(encoding="utf-8"))
        web = json.loads((ROOT / "web/data/dashboard_payload.json").read_text(encoding="utf-8"))
        best = meta["metrics_regression"][meta["model_name"]]
        self.assertEqual(web["summary"]["totalUnits"], meta["total_clean_samples"])
        self.assertEqual(web["summary"]["rSquared"], best["R2_log"])
        self.assertEqual(web["summary"]["testMAPE"], best["MAPE"])
        self.assertEqual(web["summary"]["cod"], meta["iaao_metrics"]["cod_pct"])
        self.assertEqual(len(web["clusters"]), 6)
        self.assertGreaterEqual(len(web["comparables"]), 12)


if __name__ == "__main__":
    unittest.main()
