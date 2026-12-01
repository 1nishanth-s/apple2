"""
BuildWise-AI — Phase 25: CPU Benchmark Expansion & Model Generalization Tests
"""
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from experiments.performance_prediction import config
from experiments.performance_prediction.explainability import evaluate_group_cv_and_holdout
from experiments.performance_prediction.inference import (
    load_cpu_metadata,
    load_gpu_metadata,
    predict_cpu_performance,
)
from experiments.performance_prediction.reliability import (
    STATUS_LIMITED_EVIDENCE,
    STATUS_OUTSIDE_RANGE,
    STATUS_SUPPORTED,
    assess_prediction_reliability,
    load_reliability_profiles,
)
from experiments.performance_prediction.train import build_cpu_engineered_preprocessing_pipeline
from src.api.main import app

ROOT = Path(__file__).resolve().parents[1]


class Phase25CpuExpansionAndGeneralizationTests(unittest.TestCase):
    """Regression and generalization checks for Phase 25 CPU expansion."""

    @classmethod
    def setUpClass(cls):
        cls.bench = pd.read_csv(ROOT / "data" / "benchmarks.csv")
        cls.cpu_df = pd.read_csv(config.CPU_TRAINING_CSV)
        cls.exp_df = pd.read_csv(config.CPU_EXPANSION_CSV)
        cls.cpu_meta = load_cpu_metadata()
        cls.gpu_meta = load_gpu_metadata()
        cls.profiles = load_reliability_profiles()
        cls.client = TestClient(app)

    def test_01_cpu_expansion_and_gpu_preservation(self):
        """Verifies 208 CPU training rows across 11 platforms and 139 operational + 41 archived CPU benchmarks."""
        self.assertEqual(len(self.bench[self.bench["category"] == "cpu"]), 139)
        arch_bench = pd.read_csv(ROOT / "archive" / "catalog_excluded" / "benchmarks_excluded.csv")
        self.assertEqual(len(arch_bench[arch_bench["category"] == "cpu"]), 41)
        self.assertEqual(len(self.bench[self.bench["category"] == "gpu"]), 96)
        self.assertEqual(len(self.exp_df), 28)
        self.assertEqual(len(self.cpu_df), 208)
        self.assertEqual(self.cpu_df["component_id"].nunique(), 208)
        self.assertEqual(self.cpu_df["benchmark_id"].nunique(), 208)
        self.assertEqual(self.gpu_meta["dataset"]["sample_count"], 96)
        self.assertEqual(self.gpu_meta["selected_algorithm"], "Ridge Regression (alpha=0.1)")
        self.assertEqual(set(self.exp_df["benchmark_suite"]), {"Cinebench R23"})
        self.assertEqual(set(self.exp_df["benchmark_metric"]), {"Multi-Core Score"})
        self.assertTrue(self.exp_df["source_url"].notna().all())

    def test_02_expanded_platform_coverage_and_reliability(self):
        """Confirms workstation/HEDT sockets reach >= 5 samples for SUPPORTED classification."""
        self.assertEqual(self.cpu_df["group_id"].nunique(), 11)
        self.assertIn("amd_swrx8", set(self.cpu_df["group_id"]))
        for sock in ("sTR5", "sWRX8", "sTR4", "LGA2066"):
            spec = {
                "cores": 24,
                "threads": 48,
                "boost_clock_ghz": 4.8,
                "base_clock_ghz": 3.5,
                "tdp_w": 280,
                "brand": "Intel" if sock == "LGA2066" else "AMD",
                "socket": sock,
                "ram_type": "DDR5" if sock == "sTR5" else "DDR4",
            }
            rel = assess_prediction_reliability("cpu", spec, True, profile=self.profiles["cpu"])
            self.assertEqual(rel["reliability_status"], STATUS_SUPPORTED, f"{sock} should be SUPPORTED")

    def test_03_platform_isolated_generalization_improvement(self):
        """Confirms promoted Ridge(alpha=25.0) + physical interactions generalizes cleanly."""
        self.assertEqual(self.cpu_meta["selected_algorithm"], "Ridge Regression (alpha=25.0)")
        res = evaluate_group_cv_and_holdout(
            df=self.cpu_df,
            numeric_features=config.CPU_NUMERIC_FEATURES,
            categorical_features=config.CPU_CATEGORICAL_FEATURES,
            target_col=config.CPU_TARGET,
            group_col="group_id",
            alpha=25.0,
            n_splits=5,
            preprocessor_builder=build_cpu_engineered_preprocessing_pipeline,
        )
        self.assertGreater(res["ridge_cv"]["r2_mean"], 0.90)
        self.assertGreater(res["ridge_holdout"]["r2"], 0.95)
        self.assertLess(res["ridge_cv"]["mae_mean"], res["dummy_cv"]["mae_mean"] * 0.25)

    def test_04_arrow_lake_and_threadripper_inference_accuracy(self):
        """Checks realistic positive predictions across non-SMT Arrow Lake and high-core sTR5."""
        u9_285k = {
            "cores": 24,
            "threads": 24,
            "boost_clock_ghz": 5.7,
            "base_clock_ghz": 3.7,
            "tdp_w": 250,
            "brand": "Intel",
            "socket": "LGA1851",
            "ram_type": "DDR5",
        }
        tr_9970x = {
            "cores": 32,
            "threads": 64,
            "boost_clock_ghz": 5.4,
            "base_clock_ghz": 4.0,
            "tdp_w": 350,
            "brand": "AMD",
            "socket": "sTR5",
            "ram_type": "DDR5",
        }
        preds = predict_cpu_performance([u9_285k, tr_9970x])
        self.assertTrue(np.all(np.isfinite(preds)))
        self.assertGreater(preds[0], 35000.0)
        self.assertGreater(preds[1], 55000.0)

    def test_05_build_and_upgrade_productivity_integration(self):
        """Verifies Build Mode and Upgrade Mode integration with updated CPU model."""
        build_resp = self.client.post("/api/build/recommend", json={"usage": "Productivity", "budget": 95000})
        self.assertEqual(build_resp.status_code, 200)
        nodes = build_resp.json()["nodes"]
        cpu_nodes = [n for n in nodes if n.get("data", {}).get("category") == "cpu"]
        self.assertEqual(len(cpu_nodes), 1)
        cdata = cpu_nodes[0]["data"]
        self.assertIsNotNone(cdata.get("mlPrediction"))
        self.assertIn(
            cdata["mlPrediction"]["reliabilityStatus"],
            {STATUS_SUPPORTED, STATUS_LIMITED_EVIDENCE},
        )
        self.assertNotEqual(cdata["mlPrediction"]["reliabilityStatus"], STATUS_OUTSIDE_RANGE)

        up_resp = self.client.post(
            "/api/upgrade/recommend",
            json={
                "existing": {"cpu": "Ryzen 5 3600", "gpu": "RTX 4070", "ram": "16GB DDR4", "psu": "650W"},
                "goal": "Improve Productivity / Workstation",
                "budget": 45000,
            },
        )
        self.assertEqual(up_resp.status_code, 200)
        self.assertTrue(len(up_resp.json()["nodes"]) >= 1)


if __name__ == "__main__":
    unittest.main()
