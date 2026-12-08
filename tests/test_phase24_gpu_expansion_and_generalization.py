"""
BuildWise-AI — Phase 24: GPU Benchmark Expansion & Model Generalization Tests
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
    predict_gpu_performance,
)
from experiments.performance_prediction.reliability import (
    STATUS_OUTSIDE_RANGE,
    STATUS_SUPPORTED,
    assess_prediction_reliability,
    load_reliability_profiles,
)
from src.api.main import app
from src.performance_service import get_performance_service

ROOT = Path(__file__).resolve().parents[1]


class Phase24GpuExpansionAndGeneralizationTests(unittest.TestCase):
    """Regression and generalization checks for Phase 24 GPU expansion."""

    @classmethod
    def setUpClass(cls):
        cls.bench = pd.read_csv(ROOT / "data" / "benchmarks.csv")
        cls.gpu_df = pd.read_csv(config.GPU_TRAINING_CSV)
        cls.gpu_meta = load_gpu_metadata()
        cls.cpu_meta = load_cpu_metadata()
        cls.profiles = load_reliability_profiles()
        cls.service = get_performance_service()
        cls.client = TestClient(app)

    def test_01_benchmark_expansion_and_cpu_preservation(self):
        """Verifies 96 GPU Time Spy Graphics scores and 139 operational + 41 archived CPU Cinebench rows."""
        cpu_rows = self.bench[self.bench["category"] == "cpu"]
        gpu_rows = self.bench[self.bench["category"] == "gpu"]
        self.assertEqual(len(cpu_rows), 139)
        arch_bench = pd.read_csv(ROOT / "archive" / "catalog_excluded" / "benchmarks_excluded.csv")
        self.assertEqual(len(cpu_rows) + len(arch_bench[arch_bench["category"] == "cpu"]), 180)
        self.assertEqual(len(gpu_rows), 102)
        self.assertEqual(set(gpu_rows["benchmark_suite"]), {"3DMark Time Spy"})
        self.assertEqual(set(gpu_rows["benchmark_metric"]), {"Graphics Score"})
        self.assertTrue(gpu_rows["source_url"].notna().all())
        self.assertEqual(gpu_rows["component_id"].nunique(), 102)
        self.assertGreaterEqual(self.cpu_meta["dataset"]["sample_count"], 180)

    def test_02_expanded_architecture_and_die_coverage(self):
        """Confirms expanded architecture and physical silicon die coverage."""
        self.assertEqual(len(self.gpu_df), 102)
        self.assertGreaterEqual(self.gpu_df["group_id"].nunique(), 38)
        archs = set(self.gpu_df["architecture"])
        for expected in ("Blackwell", "RDNA 4", "Xe-HPG", "Xe2-HPG", "Turing", "Ampere", "Ada Lovelace", "RDNA 3", "RDNA 2"):
            self.assertIn(expected, archs)

    def test_03_die_isolated_generalization_and_positive_holdout_r2(self):
        """Confirms GPU Ridge(alpha=1.0) achieves strong GroupKFold CV and positive Holdout R²."""
        self.assertEqual(self.gpu_meta["selected_algorithm"], "Ridge Regression (alpha=1.0)")
        res = evaluate_group_cv_and_holdout(
            df=self.gpu_df,
            numeric_features=config.GPU_NUMERIC_FEATURES,
            categorical_features=config.GPU_CATEGORICAL_FEATURES,
            target_col=config.GPU_TARGET,
            group_col="group_id",
            alpha=1.0,
            n_splits=5,
        )
        self.assertGreater(res["ridge_cv"]["r2_mean"], 0.85)
        self.assertGreater(res["ridge_holdout"]["r2"], 0.90)
        self.assertLess(res["ridge_cv"]["mae_mean"], res["dummy_cv"]["mae_mean"] * 0.35)

    def test_04_blackwell_and_rdna4_now_supported_reliability(self):
        """Confirms Blackwell+GDDR7 and RDNA 4 now pass reliability coverage as SUPPORTED."""
        rtx5070_spec = {
            "vram_gb": 12.0,
            "memory_bus_width_bits": 192,
            "memory_bandwidth_gbps": 672.0,
            "base_clock_mhz": 2330,
            "boost_clock_mhz": 2510,
            "board_power_w": 250,
            "architecture": "Blackwell",
            "chipmaker": "NVIDIA",
            "memory_type": "GDDR7",
        }
        rel_bw = assess_prediction_reliability("gpu", rtx5070_spec, True, profile=self.profiles["gpu"])
        self.assertEqual(rel_bw["reliability_status"], STATUS_SUPPORTED)

        rx9070_spec = {
            "vram_gb": 16.0,
            "memory_bus_width_bits": 256,
            "memory_bandwidth_gbps": 640.0,
            "base_clock_mhz": 2070,
            "boost_clock_mhz": 2540,
            "board_power_w": 220,
            "architecture": "RDNA 4",
            "chipmaker": "AMD",
            "memory_type": "GDDR6",
        }
        rel_rdna4 = assess_prediction_reliability("gpu", rx9070_spec, True, profile=self.profiles["gpu"])
        self.assertEqual(rel_rdna4["reliability_status"], STATUS_SUPPORTED)

        # Inference produces reasonable positive scores in range
        preds = predict_gpu_performance([rtx5070_spec, rx9070_spec])
        self.assertTrue(np.all(np.isfinite(preds)))
        self.assertGreater(preds[0], 18000.0)
        self.assertGreater(preds[1], 20000.0)

    def test_05_build_and_upgrade_integration_preserve_empirical_vs_ml(self):
        """Verifies Build Mode and Upgrade Mode integration with updated GPU model."""
        build_resp = self.client.post("/api/build/recommend", json={"usage": "Gaming", "budget": 120000})
        self.assertEqual(build_resp.status_code, 200)
        nodes = build_resp.json()["nodes"]
        gpu_nodes = [n for n in nodes if n.get("data", {}).get("category") == "gpu"]
        self.assertEqual(len(gpu_nodes), 1)
        gdata = gpu_nodes[0]["data"]
        self.assertIsNotNone(gdata.get("mlPrediction"))
        self.assertNotEqual(gdata["mlPrediction"]["reliabilityStatus"], STATUS_OUTSIDE_RANGE)

        up_resp = self.client.post(
            "/api/upgrade/recommend",
            json={
                "existing": {"cpu": "Ryzen 5 5600", "gpu": "GeForce RTX 3060 12GB", "ram": "16GB DDR4", "psu": "650W"},
                "goal": "Better Gaming Performance",
                "budget": 45000,
            },
        )
        self.assertEqual(up_resp.status_code, 200)
        self.assertTrue(len(up_resp.json()["nodes"]) >= 1)


if __name__ == "__main__":
    unittest.main()
