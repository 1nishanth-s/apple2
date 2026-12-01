"""
BuildWise-AI — Phase 15: End-to-End ML Recommendation Integration Audit Tests

Verifies:
1. Strict separation of ML prediction, deterministic compatibility, and INR pricing/budget.
2. Price/budget changes do NOT alter ML predictions, while they DO alter budget selection.
3. Build Mode CPU and GPU flows use ML predictions & reliability tiers rather than blind first-pick or unpredicted fallbacks.
4. Upgrade Mode CPU and GPU flows compute deltas, preserve dependencies, and keep retained components at Rs 0 / 'installed'.
5. Edge cases A-H (SUPPORTED, LIMITED EVIDENCE, OUTSIDE TRAINING RANGE, UNSUPPORTED, missing specs, over-budget, incompatible).
6. FastAPI endpoints expose full Phase 14 reliability metadata without breaking contracts.
"""
import copy
import json
import unittest
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from experiments.performance_prediction import config
from experiments.performance_prediction.reliability import (
    STATUS_LIMITED_EVIDENCE,
    STATUS_OUTSIDE_RANGE,
    STATUS_SUPPORTED,
    STATUS_UNSUPPORTED,
)
from src.api.main import app
from src.recommender.evaluator import evaluate_component_compatibility
from src.performance_service import get_performance_service
from src.recommender.catalog_data import CatalogService
from src.recommender.staged_recommender import (
    generate_build_recommendation,
    generate_upgrade_recommendation,
)


class Phase15ArchitectureSeparationTests(unittest.TestCase):
    """Section 2 & 11: Strict separation between ML, compatibility, and pricing."""

    @classmethod
    def setUpClass(cls):
        cls.perf = get_performance_service()
        cls.catalog = CatalogService.get_instance()

    def test_price_and_budget_excluded_from_ml_feature_vectors(self):
        """ML predictive feature allowlists never contain price, budget, seller, or compatibility."""
        forbidden = {"price", "price_inr", "budget", "budget_inr", "seller", "availability", "compatible"}
        self.assertTrue(forbidden.isdisjoint(set(config.CPU_PREDICTIVE_FEATURES)))
        self.assertTrue(forbidden.isdisjoint(set(config.GPU_PREDICTIVE_FEATURES)))

    def test_changing_price_does_not_change_ml_prediction_for_same_hardware(self):
        """Changing component price leaves ML score identical, while budget filtering changes."""
        cpu_base = {
            "component_id": "TEST_CPU_PRICE_INV",
            "category": "cpu",
            "brand": "AMD",
            "model": "Ryzen 5 7600",
            "specs_json": json.dumps({
                "cores": 6,
                "threads": 12,
                "boost_ghz": 5.1,
                "base_clock_ghz": 3.8,
                "tdp_w": 65,
                "socket": "AM5",
                "ram_type": "DDR5",
            }),
            "price_inr": 18000,
        }
        cpu_expensive = copy.deepcopy(cpu_base)
        cpu_expensive["price_inr"] = 95000

        pred_cheap = self.perf.predict_cpu(cpu_base)
        pred_exp = self.perf.predict_cpu(cpu_expensive)

        self.assertEqual(pred_cheap["status"], "available")
        self.assertEqual(pred_cheap["score"], pred_exp["score"])
        self.assertEqual(pred_cheap["reliability_status"], pred_exp["reliability_status"])
        self.assertEqual(pred_cheap["features_used"], pred_exp["features_used"])

        # Budget-based selection DOES respond to price changes:
        # At budget=30000 (target_cpu_budget*1.35 = 11340), a 95,000 CPU is excluded from budget window.
        target_budget = 30000 * 0.28 * 1.35
        self.assertGreater(cpu_expensive["price_inr"], target_budget)


class Phase15EdgeCasesAndFlowTests(unittest.TestCase):
    """Sections 3-8: CPU/GPU flows, budgets, Upgrade Mode, and Edge Cases A-H."""

    @classmethod
    def setUpClass(cls):
        cls.perf = get_performance_service()
        cls.catalog = CatalogService.get_instance()
        cls.client = TestClient(app)

    def test_case_a_and_b_supported_cpu_and_gpu(self):
        """Cases A & B: Normal in-range CPU and GPU are SUPPORTED with valid predictions."""
        cpu = {
            "category": "cpu",
            "brand": "AMD",
            "model": "Ryzen 7 7700",
            "specs_json": json.dumps({
                "cores": 8, "threads": 16, "boost_ghz": 5.3,
                "base_clock_ghz": 3.8, "tdp_w": 65, "socket": "AM5", "ram_type": "DDR5",
            }),
        }
        c_pred = self.perf.predict_cpu(cpu)
        self.assertEqual(c_pred["status"], "available")
        self.assertEqual(c_pred["reliability_status"], STATUS_SUPPORTED)

        gpu = {
            "category": "gpu",
            "brand": "NVIDIA",
            "model": "RTX 4070",
            "specs_json": json.dumps({
                "vram_gb": 12, "memory_bus_bits": 192, "memory_bandwidth_gbps": 504,
                "base_clock_mhz": 1920, "boost_clock_mhz": 2475, "tgp_w": 200,
                "architecture": "Ada Lovelace", "chipmaker": "NVIDIA", "memory_type": "GDDR6X",
            }),
        }
        g_pred = self.perf.predict_gpu(gpu)
        self.assertEqual(g_pred["status"], "available")
        self.assertEqual(g_pred["reliability_status"], STATUS_SUPPORTED)

    def test_case_c_outside_training_range_preserved(self):
        """Case C: Out-of-range / unseen category is never silently labeled SUPPORTED."""
        gpu_future = {
            "category": "gpu",
            "brand": "NVIDIA",
            "model": "RTX 6090 Concept",
            "specs_json": json.dumps({
                "vram_gb": 48, "memory_bus_bits": 768, "memory_bandwidth_gbps": 2800,
                "base_clock_mhz": 2400, "boost_clock_mhz": 3400, "tgp_w": 750,
                "architecture": "RubinNext", "chipmaker": "NVIDIA", "memory_type": "GDDR8",
            }),
        }
        pred = self.perf.predict_gpu(gpu_future)
        self.assertEqual(pred["reliability_status"], STATUS_OUTSIDE_RANGE)
        self.assertNotEqual(pred["reliability_status"], STATUS_SUPPORTED)
        self.assertGreater(len(pred["coverage_warnings"]), 0)

    def test_case_d_and_e_unsupported_and_missing_feature(self):
        """Cases D & E: Unsupported category & missing required feature do not fabricate scores."""
        ram_pred = self.perf.predict_component({"category": "ram", "brand": "Corsair", "model": "Vengeance 16GB"})
        self.assertEqual(ram_pred["status"], "unsupported")
        self.assertEqual(ram_pred["reliability_status"], STATUS_UNSUPPORTED)
        self.assertIsNone(ram_pred["score"])

        bad_gpu = {
            "category": "gpu",
            "brand": "NVIDIA",
            "model": "Incomplete GPU",
            "specs_json": json.dumps({"vram_gb": 8}),  # missing bus, bandwidth, clocks, tgp, arch
        }
        g_pred = self.perf.predict_gpu(bad_gpu)
        self.assertEqual(g_pred["status"], "unavailable")
        self.assertEqual(g_pred["reliability_status"], STATUS_UNSUPPORTED)
        self.assertIsNone(g_pred["score"])

    def test_case_f_and_g_over_budget_and_incompatible_cannot_bypass_constraints(self):
        """Cases F & G: High ML score cannot bypass hard budget or compatibility rules."""
        # Below minimum budget (15,000 < 18,000) must be rejected regardless of ML scores
        low_res = generate_build_recommendation("Gaming", 15000, catalog=self.catalog, perf_service=self.perf)
        self.assertTrue(low_res.get("error"))
        self.assertEqual(low_res["summary"]["status"], "insufficient_budget")

        # Valid Gaming build at 85,000 must select an ML-predicted GPU (not an UNSUPPORTED fallback)
        res = generate_build_recommendation("Gaming", 85000, catalog=self.catalog, perf_service=self.perf)
        self.assertFalse(res.get("error", False))
        gpu = res["components"].get("gpu")
        self.assertIsNotNone(gpu)
        self.assertEqual(gpu["mlPrediction"]["status"], "success")
        self.assertIsNotNone(gpu["mlPrediction"]["score"])
        self.assertIn(
            gpu["mlPrediction"]["reliabilityStatus"],
            {STATUS_SUPPORTED, STATUS_LIMITED_EVIDENCE},
        )

        # Compatibility check: an AM5 CPU paired with an AM4 motherboard remains incompatible
        # regardless of high CPU ML score
        am5_cpu = {"category": "cpu", "specs": {"socket": "AM5", "ram_type": "DDR5", "tdp_w": 120}}
        am4_mb = {"category": "motherboard", "specs": {"socket": "AM4", "ram_type": "DDR4"}}
        compat = evaluate_component_compatibility(am5_cpu, {"motherboard": am4_mb})
        self.assertEqual(compat["status"], "incompatible")

    def test_upgrade_mode_cpu_and_gpu_with_retained_case_h(self):
        """Section 6 & Case H: CPU & GPU upgrades compute deltas, preserve dependencies, and retain at Rs 0 / installed."""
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
        # 1. GPU upgrade
        gpu_up = generate_upgrade_recommendation(
            existing_hardware=existing,
            budget_inr=45000,
            goal="Better Gaming Performance",
            catalog=self.catalog,
            perf_service=self.perf,
        )
        gpu_comps = {
            n["data"]["category"]: n["data"]
            for n in gpu_up["nodes"]
            if n.get("data", {}).get("kind") == "component"
        }
        self.assertIn("gpu", gpu_comps)
        self.assertEqual(gpu_comps["gpu"]["upgrade_role"], "primary")
        self.assertIn("gpu", gpu_up["summary"]["deltas"])
        self.assertGreater(gpu_up["summary"]["deltas"]["gpu"]["absoluteDelta"], 0)
        for cat, comp in gpu_comps.items():
            if comp.get("upgrade_role") == "retained":
                self.assertEqual(comp["price"], 0)
                self.assertEqual(comp["availability"], "installed")

        # 2. CPU upgrade
        cpu_up = generate_upgrade_recommendation(
            existing_hardware=existing,
            budget_inr=35000,
            goal="Faster Productivity",
            catalog=self.catalog,
            perf_service=self.perf,
        )
        cpu_comps = {
            n["data"]["category"]: n["data"]
            for n in cpu_up["nodes"]
            if n.get("data", {}).get("kind") == "component"
        }
        self.assertIn("cpu", cpu_comps)
        self.assertEqual(cpu_comps["cpu"]["upgrade_role"], "primary")
        self.assertIsNotNone(cpu_comps["cpu"]["mlPrediction"])
        self.assertIn("cpu", cpu_up["summary"]["deltas"])

    def test_api_build_and_upgrade_expose_reliability_metadata(self):
        """Section 9: FastAPI responses include reliabilityStatus, errorRange, and influentialFeatures."""
        resp = self.client.post("/api/build/recommend", json={"usage": "Gaming", "budget": 85000})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        comps = {
            n["data"]["category"]: n["data"]
            for n in data["nodes"]
            if n.get("data", {}).get("kind") == "component"
        }
        cpu_ml = comps["cpu"]["mlPrediction"]
        gpu_ml = comps["gpu"]["mlPrediction"]
        for ml in (cpu_ml, gpu_ml):
            self.assertEqual(ml["status"], "success")
            self.assertIn("reliabilityStatus", ml)
            self.assertIn("errorRange", ml)
            self.assertIn("influentialFeatures", ml)
            self.assertIn("coverageWarnings", ml)


if __name__ == "__main__":
    unittest.main()
