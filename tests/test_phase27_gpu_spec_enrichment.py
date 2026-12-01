"""
BuildWise-AI — Phase 27: GPU Specification Enrichment & Prediction Coverage Tests
"""

import hashlib
import math
import unittest
from pathlib import Path

import pandas as pd

from experiments.performance_prediction.reliability import (
    STATUS_LIMITED_EVIDENCE,
    STATUS_OUTSIDE_RANGE,
    STATUS_SUPPORTED,
    STATUS_UNSUPPORTED,
)
from experiments.performance_prediction.service import PerformancePredictionService

ROOT = Path(__file__).resolve().parent.parent

EXPECTED_SHA256 = {
    "data/components.csv": "271c817fcc63ae3dd777ed6b35f7acfa5f76f9a9b796a6cddd2fd28096f93615",
    "data/prices.csv": "fe5f148e4a3481ffec1eda4248db6e98140dcedef6f14fac85558c32ddb8b262",
    "data/benchmarks.csv": "c6364c3d2e22c1f4e595b7e19f08d9b30e52cd0053568c0a10e2aad9d4967728",
    "experiments/performance_prediction/models/best_gpu_pipeline.joblib": "5c8828081f8b6c12a5610d18c4258e3936873007790a4181f3ae43c3727399d9",
    "experiments/performance_prediction/models/best_cpu_pipeline.joblib": "90620358a674e2210741ebae9d0167f2ecbdd45e5b28ce6fc4b81c2a51e10b71",
}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class TestPhase27GpuSpecEnrichment(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.df_comp = pd.read_csv(ROOT / "data" / "components.csv")
        cls.df_bench = pd.read_csv(ROOT / "data" / "benchmarks.csv")
        cls.df_mkt = pd.read_csv(ROOT / "data" / "component_market_status.csv")
        cls.df_specs = pd.read_csv(ROOT / "data" / "ml" / "gpu_specifications_v1.csv")
        cls.df_gpu = cls.df_comp[cls.df_comp["category"] == "gpu"].merge(
            cls.df_mkt[["component_id", "lifecycle_status", "indian_market_status"]],
            on="component_id",
            how="left",
        )
        cls.perf = PerformancePredictionService()

    def test_core_datasets_and_models_untouched(self) -> None:
        for rel_path, expected in EXPECTED_SHA256.items():
            self.assertEqual(_sha256(ROOT / rel_path), expected, f"Modified {rel_path}")
        df_train = pd.read_csv(ROOT / "experiments" / "performance_prediction" / "data" / "gpu_training_dataset.csv")
        self.assertEqual(len(df_train), 96)

    def test_enrichment_provenance_and_uniqueness(self) -> None:
        self.assertEqual(len(self.df_specs), 168)
        self.assertEqual(self.df_specs["component_id"].nunique(), 168)
        self.assertFalse(self.df_specs.duplicated(subset=["component_id"]).any())

        # All enriched entries belong to catalog GPUs and carry verified HTTPS provenance
        gpu_ids = set(self.df_gpu["component_id"])
        self.assertTrue(set(self.df_specs["component_id"]).issubset(gpu_ids))

        phase27_rows = self.df_specs[self.df_specs["verification_date"] == "2026-11-28"]
        self.assertEqual(phase27_rows["component_id"].nunique(), 72)
        self.assertEqual(len(phase27_rows), 72)
        self.assertTrue((phase27_rows["verification_status"] == "verified").all())
        self.assertTrue(phase27_rows["source_name"].astype(str).str.strip().ne("").all())
        self.assertTrue(phase27_rows["source_url"].astype(str).str.startswith("https://").all())

    def test_full_gpu_catalog_prediction_and_market_coverage(self) -> None:
        self.assertEqual(len(self.df_gpu), 168)

        results = []
        for _, row in self.df_gpu.iterrows():
            res = self.perf.predict_component(row.to_dict())
            self.assertNotEqual(res["status"], "error", f"Error on {row['component_id']}: {res}")
            if res["status"] == "available":
                self.assertIsNotNone(res["score"])
                self.assertFalse(math.isnan(res["score"]))
                self.assertGreater(res["score"], 0.0)
            results.append((row, res))

        avail = [r for r in results if r[1]["status"] == "available"]
        unavail = [r for r in results if r[1]["status"] == "unavailable"]
        self.assertEqual(len(avail), 168)
        self.assertEqual(len(unavail), 0)

        rel_counts = pd.Series([r[1]["reliability_status"] for r in results]).value_counts().to_dict()
        self.assertEqual(
            rel_counts,
            {
                STATUS_SUPPORTED: 108,
                STATUS_LIMITED_EVIDENCE: 54,
                STATUS_OUTSIDE_RANGE: 6,
            },
        )

        # 100% of market-eligible (ACTIVE and UNKNOWN) VERIFIED_INDIAN_LISTING GPUs are predictable
        eligible = [
            (row, res)
            for row, res in results
            if row["indian_market_status"] == "VERIFIED_INDIAN_LISTING"
            and row["lifecycle_status"] in {"ACTIVE", "UNKNOWN"}
        ]
        self.assertEqual(len(eligible), 168)
        self.assertTrue(all(res["status"] == "available" for _, res in eligible))

        active_verified = [r for r in eligible if r[0]["lifecycle_status"] == "ACTIVE"]
        self.assertEqual(len(active_verified), 150)

    def test_outside_range_and_unsupported_preservation(self) -> None:
        by_id = {
            row["component_id"]: self.perf.predict_component(row.to_dict())
            for _, row in self.df_gpu.iterrows()
        }

        for cid in ("CAND_GPU_012", "CAND_GPU_036", "CAND_GPU_039", "CAND_GPU_067", "CAND_GPU_074", "CAND_GPU_126"):
            self.assertEqual(by_id[cid]["status"], "available")
            self.assertEqual(by_id[cid]["reliability_status"], STATUS_OUTSIDE_RANGE)

        arch_df = pd.read_csv(ROOT / "archive" / "catalog_excluded" / "components_excluded.csv")
        arch_by_id = {
            row["component_id"]: self.perf.predict_component(row.to_dict())
            for _, row in arch_df.iterrows()
        }
        for cid in ("gpu-rtx-5080-fe", "CAND_GPU_075"):
            self.assertNotIn(cid, by_id)
            self.assertEqual(arch_by_id[cid]["status"], "unavailable")
            self.assertEqual(arch_by_id[cid]["reliability_status"], STATUS_UNSUPPORTED)

        # Benchmarked training GPUs stay available and inside supported/limited range
        bench_gpu_ids = set(self.df_bench[self.df_bench["component_id"].isin(self.df_gpu["component_id"])]["component_id"])
        self.assertEqual(len(bench_gpu_ids), 96)
        for cid in bench_gpu_ids:
            self.assertEqual(by_id[cid]["status"], "available")
            self.assertIn(by_id[cid]["reliability_status"], {STATUS_SUPPORTED, STATUS_LIMITED_EVIDENCE})

    def test_missing_specs_remain_unsupported(self) -> None:
        synthetic_incomplete = {
            "component_id": "SYNTHETIC_INCOMPLETE_GPU",
            "category": "gpu",
            "brand": "NVIDIA",
            "model": "Synthetic Unknown GPU",
            "vram_gb": 12.0,
            "tdp_w": 200.0,
        }
        res = self.perf.predict_gpu(synthetic_incomplete)
        self.assertEqual(res["status"], "unavailable")
        self.assertEqual(res["reliability_status"], STATUS_UNSUPPORTED)


if __name__ == "__main__":
    unittest.main()
