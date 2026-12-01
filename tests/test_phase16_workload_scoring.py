"""
BuildWise-AI — Phase 16: Workload-Aware Performance Scoring & Budget Optimization Tests

Covers:
1. Independent CPU & GPU p05–p95 clipped normalization.
2. Workload Profiles (Gaming, Productivity, General Purpose) & validation.
3. Overall Workload Performance Score & Phase 14 reliability preservation.
4. Build Mode & Upgrade Mode workload scoring integration.
5. FastAPI serialization, SQLite persistence, and CSV/PDF export integration.
"""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from src.api.main import app
from src.export.csv_exporter import generate_build_csv, generate_upgrade_csv
from src.export.pdf_exporter import generate_build_pdf, generate_upgrade_pdf
from src.performance_service import get_performance_service
from src.recommender.catalog_data import CatalogService
from src.recommender.staged_recommender import (
    generate_build_recommendation,
    generate_upgrade_recommendation,
)
from src.recommender.workload_scoring import (
    NORMALIZATION_VERSION,
    WORKLOAD_PROFILES,
    WorkloadProfile,
    compute_overall_workload_score,
    compute_upgrade_workload_comparison,
    normalize_benchmark_score,
    resolve_workload_profile,
    validate_workload_profiles,
)
from src.storage.db import get_project, init_db, save_project


class Phase16NormalizationAndProfilesTests(unittest.TestCase):
    """Tests for independent CPU/GPU normalization and workload profile validation."""

    def test_cpu_and_gpu_normalized_independently_within_0_100(self):
        cpu_low = normalize_benchmark_score(5000.0, "cpu")
        cpu_high = normalize_benchmark_score(30000.0, "cpu")
        gpu_low = normalize_benchmark_score(9000.0, "gpu")
        gpu_high = normalize_benchmark_score(25000.0, "gpu")

        self.assertGreater(cpu_high, cpu_low)
        self.assertGreater(gpu_high, gpu_low)
        for v in (cpu_low, cpu_high, gpu_low, gpu_high):
            self.assertGreaterEqual(v, 0.0)
            self.assertLessEqual(v, 100.0)

        # Same numeric raw score produces different indices because CPU and GPU scales are independent
        self.assertNotEqual(
            normalize_benchmark_score(15000.0, "cpu"),
            normalize_benchmark_score(15000.0, "gpu"),
        )

    def test_normalization_handles_outliers_and_missing_safely(self):
        self.assertEqual(normalize_benchmark_score(98500.0, "cpu"), 100.0)
        self.assertEqual(normalize_benchmark_score(1000.0, "cpu"), 0.0)
        self.assertIsNone(normalize_benchmark_score(None, "cpu"))
        self.assertIsNone(normalize_benchmark_score(-500.0, "gpu"))
        self.assertIsNone(normalize_benchmark_score(10000.0, "ram"))

    def test_workload_profiles_weights_and_validation(self):
        gaming = WORKLOAD_PROFILES["Gaming"]
        prod = WORKLOAD_PROFILES["Productivity"]
        gen = WORKLOAD_PROFILES["General Purpose"]

        self.assertGreater(gaming.gpu_weight, gaming.cpu_weight)
        self.assertGreater(prod.cpu_weight, prod.gpu_weight)
        self.assertEqual(gen.cpu_weight, gen.gpu_weight)
        validate_workload_profiles(WORKLOAD_PROFILES)

        # Invalid negative weight or sum != 1.0 rejected
        with self.assertRaises(ValueError):
            validate_workload_profiles({
                "BadNeg": WorkloadProfile("BadNeg", -0.2, 1.2, "d", "r")
            })
        with self.assertRaises(ValueError):
            validate_workload_profiles({
                "BadSum": WorkloadProfile("BadSum", 0.4, 0.4, "d", "r")
            })


class Phase16OverallScoreTests(unittest.TestCase):
    """Tests for overall workload score calculation, missing predictions, and reliability."""

    def test_weighted_calculation_and_different_workloads_produce_different_rankings(self):
        cpu_strong = {"status": "available", "score": 32000.0, "reliability_status": "SUPPORTED"}
        gpu_mid = {"status": "available", "score": 14000.0, "reliability_status": "SUPPORTED"}

        cpu_mid = {"status": "available", "score": 14000.0, "reliability_status": "SUPPORTED"}
        gpu_strong = {"status": "available", "score": 26000.0, "reliability_status": "SUPPORTED"}

        # Gaming (GPU-weighted) should prefer (cpu_mid, gpu_strong)
        g_a = compute_overall_workload_score(cpu_strong, gpu_mid, "Gaming")
        g_b = compute_overall_workload_score(cpu_mid, gpu_strong, "Gaming")
        self.assertGreater(g_b["overall_performance_score"], g_a["overall_performance_score"])

        # Productivity (CPU-weighted) should prefer (cpu_strong, gpu_mid)
        p_a = compute_overall_workload_score(cpu_strong, gpu_mid, "Productivity")
        p_b = compute_overall_workload_score(cpu_mid, gpu_strong, "Productivity")
        self.assertGreater(p_a["overall_performance_score"], p_b["overall_performance_score"])

        # Exact weighted math check
        expected = round(g_a["cpu_performance_index"] * 0.30 + g_a["gpu_performance_index"] * 0.70, 1)
        self.assertEqual(g_a["overall_performance_score"], expected)
        self.assertEqual(g_a["normalization_version"], NORMALIZATION_VERSION)

    def test_missing_and_unsupported_predictions_are_never_treated_as_zero(self):
        valid_cpu = {"status": "available", "score": 18000.0, "reliability_status": "SUPPORTED"}
        missing_gpu = {"status": "unavailable", "score": None, "reliability_status": "UNSUPPORTED", "message": "Missing VRAM"}

        res = compute_overall_workload_score(valid_cpu, missing_gpu, "Gaming")
        self.assertEqual(res["scoring_status"], "incomplete")
        self.assertIsNone(res["overall_performance_score"])
        self.assertIsNotNone(res["cpu_performance_index"])
        self.assertIsNone(res["gpu_performance_index"])

        res_both = compute_overall_workload_score(None, missing_gpu, "Gaming")
        self.assertEqual(res_both["scoring_status"], "unavailable")
        self.assertIsNone(res_both["overall_performance_score"])

    def test_reliability_warnings_preserved_without_fake_percentages(self):
        cpu_warn = {
            "status": "available",
            "score": 18000.0,
            "reliability_status": "LIMITED EVIDENCE",
            "coverage_warnings": ["'base_clock_ghz' is missing and was median-imputed."],
        }
        gpu_ood = {
            "status": "available",
            "score": 32000.0,
            "reliability_status": "OUTSIDE TRAINING RANGE",
            "coverage_warnings": ["'vram_gb' (32) exceeds max (24)."],
        }
        res = compute_overall_workload_score(cpu_warn, gpu_ood, "Gaming")
        self.assertEqual(res["scoring_status"], "complete_with_warnings")
        self.assertEqual(res["reliability_summary"], "OUTSIDE TRAINING RANGE")
        self.assertEqual(len(res["reliability_warnings"]), 2)

    def test_price_change_does_not_alter_performance_index(self):
        perf = get_performance_service()
        cpu_a = {
            "category": "cpu", "brand": "AMD", "model": "Ryzen 5 7600", "price_inr": 18000,
            "specs_json": json.dumps({"cores": 6, "threads": 12, "boost_ghz": 5.1, "base_clock_ghz": 3.8, "tdp_w": 65, "socket": "AM5", "ram_type": "DDR5"}),
        }
        cpu_b = copy.deepcopy(cpu_a)
        cpu_b["price_inr"] = 75000

        idx_a = normalize_benchmark_score(perf.predict_cpu(cpu_a)["score"], "cpu")
        idx_b = normalize_benchmark_score(perf.predict_cpu(cpu_b)["score"], "cpu")
        self.assertEqual(idx_a, idx_b)


class Phase16EndToEndIntegrationTests(unittest.TestCase):
    """Tests Build Mode, Upgrade Mode, API, SQLite Persistence, and PDF/CSV Exports."""

    @classmethod
    def setUpClass(cls):
        cls.catalog = CatalogService.get_instance()
        cls.perf = get_performance_service()
        cls.client = TestClient(app)

    def test_build_mode_computes_consistent_workload_score(self):
        res = generate_build_recommendation("Gaming", 85000, catalog=self.catalog, perf_service=self.perf)
        ws = res["summary"]["workloadScore"]
        self.assertEqual(ws["workload_profile"], "Gaming")
        self.assertEqual(ws["cpu_weight"], 0.30)
        self.assertEqual(ws["gpu_weight"], 0.70)
        self.assertIsNotNone(ws["overall_performance_score"])

        cpu_idx = res["components"]["cpu"]["mlPrediction"]["performanceIndex"]
        gpu_idx = res["components"]["gpu"]["mlPrediction"]["performanceIndex"]
        self.assertEqual(ws["cpu_performance_index"], cpu_idx)
        self.assertEqual(ws["gpu_performance_index"], gpu_idx)
        self.assertEqual(ws["overall_performance_score"], round(cpu_idx * 0.30 + gpu_idx * 0.70, 1))

    def test_upgrade_mode_before_after_comparison_and_missing_baseline(self):
        existing = {
            "cpu": "AMD Ryzen 5 3600",
            "gpu": "MSI GeForce RTX 3050 6GB VENTUS 2X OC 6GB",
            "motherboard": "MSI B450 TOMAHAWK MAX",
            "ram": "Corsair Vengeance LPX 16GB",
            "psu": "Corsair CV450 450W",
            "storage": "Kingston A400 480GB",
            "case": "DeepCool CC560 V2",
            "cooler": "AMD Wraith Stealth",
        }
        up = generate_upgrade_recommendation(existing, 45000, "Better Gaming Performance", catalog=self.catalog, perf_service=self.perf)
        wc = up["summary"]["workloadComparison"]
        self.assertEqual(wc["workload_profile"], "Gaming")
        self.assertEqual(wc["normalization_version"], NORMALIZATION_VERSION)
        self.assertGreater(wc["absolute_score_diff"], 0)
        self.assertGreater(wc["percentage_score_diff"], 0)

        # Missing baseline GPU yields incomplete comparison honestly
        comp_inc = compute_upgrade_workload_comparison(
            current_cpu_pred={"status": "available", "score": 12000.0, "reliability_status": "SUPPORTED"},
            current_gpu_pred=None,
            recommended_cpu_pred={"status": "available", "score": 12000.0, "reliability_status": "SUPPORTED"},
            recommended_gpu_pred={"status": "available", "score": 20000.0, "reliability_status": "SUPPORTED"},
            workload_name="Gaming",
        )
        self.assertEqual(comp_inc["comparison_status"], "incomplete")
        self.assertIsNone(comp_inc["absolute_score_diff"])

    def test_api_persistence_and_exports_preserve_workload_scores(self):
        # 1. API Build Recommend
        resp = self.client.post("/api/build/recommend", json={"usage": "Gaming", "budget": 85000})
        self.assertEqual(resp.status_code, 200)
        build_data = resp.json()
        self.assertIn("workloadScore", build_data["summary"])

        # 2. SQLite Persistence round-trip
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_phase16.db"
            init_db(db_path)
            proj_payload = {
                "id": "p_phase16_test",
                "mode": "build",
                "name": "Phase 16 Gaming Build",
                "inputs": {"usage": "Gaming", "budget": 85000},
                "recommendationSnapshot": build_data,
                "nodes": build_data["nodes"],
                "edges": build_data["edges"],
                "summary": build_data["summary"],
            }
            save_project(proj_payload, db_path=db_path)
            loaded = get_project("p_phase16_test", db_path=db_path)
            self.assertIsNotNone(loaded)
            self.assertEqual(
                loaded["summary"]["workloadScore"]["overall_performance_score"],
                build_data["summary"]["workloadScore"]["overall_performance_score"],
            )

            # 3. CSV & PDF Exports contain workload score & normalization version
            csv_str = generate_build_csv(loaded)
            self.assertIn("Workload Profile", csv_str)
            self.assertIn("Overall Workload Score (0-100)", csv_str)
            self.assertIn(NORMALIZATION_VERSION, csv_str)

            pdf_bytes = generate_build_pdf(loaded)
            self.assertTrue(pdf_bytes.startswith(b"%PDF"))

        # 4. Upgrade Mode CSV & PDF Exports
        up_resp = self.client.post(
            "/api/upgrade/recommend",
            json={
                "existing": {
                    "cpu": "AMD Ryzen 5 3600",
                    "gpu": "MSI GeForce RTX 3050 6GB VENTUS 2X OC 6GB",
                    "motherboard": "MSI B450 TOMAHAWK MAX",
                    "ram": "Corsair Vengeance LPX 16GB",
                    "psu": "Corsair CV450 450W",
                    "storage": "Kingston A400 480GB",
                    "case": "DeepCool CC560 V2",
                    "cooler": "AMD Wraith Stealth",
                },
                "budget": 45000,
                "goal": "Better Gaming Performance",
            },
        )
        self.assertEqual(up_resp.status_code, 200)
        up_data = up_resp.json()
        self.assertIn("workloadComparison", up_data["summary"])
        up_proj = {
            "id": "p_phase16_up_test",
            "mode": "upgrade",
            "name": "Phase 16 Gaming Upgrade",
            "inputs": {"goal": "Better Gaming Performance", "budget": 45000},
            "recommendationSnapshot": up_data,
            "nodes": up_data["nodes"],
            "edges": up_data["edges"],
            "summary": up_data["summary"],
        }
        up_csv = generate_upgrade_csv(up_proj)
        self.assertIn("Workload-Aware Performance Score Comparison", up_csv)
        self.assertIn("Recommended Overall Workload Score", up_csv)
        up_pdf = generate_upgrade_pdf(up_proj)
        self.assertTrue(up_pdf.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
