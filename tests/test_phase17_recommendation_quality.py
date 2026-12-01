"""
BuildWise-AI — Phase 17: Workload-Aware Recommendation Quality & Selection Optimization Tests

Covers all Section 12 requirements (A–J):
A. Workload profile propagation
B. Gaming vs Productivity vs General Purpose selection on identical controlled inputs
C. Budget allocation & supporting-component reserve behaviour
D. Price changes affecting selection without changing ML predictions
E. Absolute deterministic compatibility constraints
F. Incomplete and unreliable prediction handling
G. Dependency costs and retained upgrade components
H. Final workload score consistency
I. Multi-budget recommendation scenarios
J. API, SQLite persistence, and CSV/PDF export consistency
"""
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from src.api.main import app
from src.export.csv_exporter import generate_build_csv, generate_upgrade_csv
from src.export.pdf_exporter import generate_build_pdf
from src.performance_service import get_performance_service
from src.recommender.catalog_data import CatalogService
from src.recommender.staged_recommender import (
    _normalize_usage,
    generate_build_recommendation,
    generate_upgrade_recommendation,
)
from src.recommender.workload_scoring import NORMALIZATION_VERSION, resolve_workload_profile
from src.storage.db import get_project, init_db, save_project


def _build_controlled_catalog() -> CatalogService:
    """Creates an isolated deterministic CatalogService with controlled CPU/GPU trade-offs."""
    components = [
        # CPUs: Mid (Rs 15,000), Balanced (Rs 25,000), High (Rs 35,000)
        {
            "component_id": "C_CPU_MID", "category": "cpu", "brand": "AMD", "model": "Ctrl Ryzen 5 Mid",
            "specs_json": json.dumps({"cores": 6, "threads": 12, "boost_ghz": 4.6, "base_clock_ghz": 3.6, "tdp_w": 65, "socket": "AM5", "ram_type": "DDR5"}),
        },
        {
            "component_id": "C_CPU_BAL", "category": "cpu", "brand": "AMD", "model": "Ctrl Ryzen 7 Bal",
            "specs_json": json.dumps({"cores": 10, "threads": 20, "boost_ghz": 5.0, "base_clock_ghz": 3.8, "tdp_w": 105, "socket": "AM5", "ram_type": "DDR5"}),
        },
        {
            "component_id": "C_CPU_HIGH", "category": "cpu", "brand": "AMD", "model": "Ctrl Ryzen 9 High",
            "specs_json": json.dumps({"cores": 16, "threads": 32, "boost_ghz": 5.5, "base_clock_ghz": 4.2, "tdp_w": 170, "socket": "AM5", "ram_type": "DDR5"}),
        },
        # GPUs: Mid (Rs 20,000), Balanced (Rs 30,000), High (Rs 40,000)
        {
            "component_id": "C_GPU_MID", "category": "gpu", "brand": "NVIDIA", "model": "Ctrl RTX Mid",
            "specs_json": json.dumps({"vram_gb": 8, "memory_bus_bits": 128, "memory_bandwidth_gbps": 288, "base_clock_mhz": 1800, "boost_clock_mhz": 2400, "tgp_w": 150, "architecture": "Ada Lovelace", "chipmaker": "NVIDIA", "memory_type": "GDDR6", "length_mm": 240}),
        },
        {
            "component_id": "C_GPU_BAL", "category": "gpu", "brand": "NVIDIA", "model": "Ctrl RTX Bal",
            "specs_json": json.dumps({"vram_gb": 12, "memory_bus_bits": 192, "memory_bandwidth_gbps": 504, "base_clock_mhz": 1920, "boost_clock_mhz": 2500, "tgp_w": 200, "architecture": "Ada Lovelace", "chipmaker": "NVIDIA", "memory_type": "GDDR6X", "length_mm": 260}),
        },
        {
            "component_id": "C_GPU_HIGH", "category": "gpu", "brand": "NVIDIA", "model": "Ctrl RTX High",
            "specs_json": json.dumps({"vram_gb": 16, "memory_bus_bits": 256, "memory_bandwidth_gbps": 768, "base_clock_mhz": 2200, "boost_clock_mhz": 2610, "tgp_w": 285, "architecture": "Ada Lovelace", "chipmaker": "NVIDIA", "memory_type": "GDDR6X", "length_mm": 290}),
        },
        # Supporting components totaling Rs 25,000
        {
            "component_id": "C_MB_AM5", "category": "motherboard", "brand": "MSI", "model": "Ctrl B650M",
            "specs_json": json.dumps({"socket": "AM5", "chipset": "B650", "form_factor": "mATX", "ram_type": "DDR5"}),
        },
        {
            "component_id": "C_MB_AM4_INCOMPAT", "category": "motherboard", "brand": "MSI", "model": "Ctrl B450 Incompat",
            "specs_json": json.dumps({"socket": "AM4", "chipset": "B450", "form_factor": "mATX", "ram_type": "DDR4"}),
        },
        {
            "component_id": "C_RAM_DDR5", "category": "ram", "brand": "Kingston", "model": "Ctrl 16GB DDR5",
            "specs_json": json.dumps({"ram_type": "DDR5", "capacity_gb": 16, "speed_mhz": 5600}),
        },
        {
            "component_id": "C_SSD", "category": "storage", "brand": "WD", "model": "Ctrl 1TB NVMe",
            "specs_json": json.dumps({"capacity_gb": 1000, "interface": "NVMe", "form_factor": "M.2"}),
        },
        {
            "component_id": "C_PSU", "category": "psu", "brand": "Corsair", "model": "Ctrl 750W",
            "specs_json": json.dumps({"wattage_w": 750, "efficiency": "80+ Gold", "form_factor": "ATX"}),
        },
        {
            "component_id": "C_CASE", "category": "case", "brand": "DeepCool", "model": "Ctrl Case",
            "specs_json": json.dumps({"supported_form_factors": ["ATX", "mATX", "ITX"], "max_gpu_length_mm": 340, "max_cooler_height_mm": 165}),
        },
        {
            "component_id": "C_COOLER", "category": "cooler", "brand": "DeepCool", "model": "Ctrl AK400",
            "specs_json": json.dumps({"supported_sockets": ["AM5", "AM4"], "height_mm": 155, "tdp_rating_w": 220}),
        },
    ]
    prices = [
        {"component_id": "C_CPU_MID", "price_inr": 15000, "availability": "available", "seller": "TestStore"},
        {"component_id": "C_CPU_BAL", "price_inr": 23000, "availability": "available", "seller": "TestStore"},
        {"component_id": "C_CPU_HIGH", "price_inr": 32000, "availability": "available", "seller": "TestStore"},
        {"component_id": "C_GPU_MID", "price_inr": 15000, "availability": "available", "seller": "TestStore"},
        {"component_id": "C_GPU_BAL", "price_inr": 25000, "availability": "available", "seller": "TestStore"},
        {"component_id": "C_GPU_HIGH", "price_inr": 38000, "availability": "available", "seller": "TestStore"},
        {"component_id": "C_MB_AM5", "price_inr": 9000, "availability": "available", "seller": "TestStore"},
        {"component_id": "C_MB_AM4_INCOMPAT", "price_inr": 4000, "availability": "available", "seller": "TestStore"},
        {"component_id": "C_RAM_DDR5", "price_inr": 4500, "availability": "available", "seller": "TestStore"},
        {"component_id": "C_SSD", "price_inr": 4500, "availability": "available", "seller": "TestStore"},
        {"component_id": "C_PSU", "price_inr": 4000, "availability": "available", "seller": "TestStore"},
        {"component_id": "C_CASE", "price_inr": 3000, "availability": "available", "seller": "TestStore"},
        {"component_id": "C_COOLER", "price_inr": 1800, "availability": "available", "seller": "TestStore"},
    ]

    for p in prices:
        p["price_type"] = "retailer_observation"
        p["freshness"] = "recent"

    cat = object.__new__(CatalogService)
    cat.df_components = pd.DataFrame(components)
    cat.df_prices = pd.DataFrame(prices)
    cat.df_benchmarks = pd.DataFrame(columns=["component_id", "cinebench_r23_multi", "timespy_graphics"])
    cat.components_lookup = {c["component_id"]: c for c in components}
    cat.prices_lookup = {p["component_id"]: [p] for p in prices}
    cat.benchmarks_lookup = {}
    return cat


class Phase17WorkloadQualityTests(unittest.TestCase):
    """Tests A–J for workload-aware component selection and recommendation quality."""

    @classmethod
    def setUpClass(cls):
        cls.perf = get_performance_service()
        cls.prod_catalog = CatalogService.get_instance()
        cls.ctrl_catalog = _build_controlled_catalog()
        cls.client = TestClient(app)

    def test_a_workload_profile_propagation(self):
        """A. Workload profiles normalize consistently and handle invalid inputs safely."""
        self.assertEqual(_normalize_usage("Gaming"), "gaming")
        self.assertEqual(_normalize_usage("Productivity"), "productivity")
        self.assertEqual(_normalize_usage("General Purpose"), "general purpose")
        self.assertEqual(_normalize_usage("Unknown Custom Mode"), "general purpose")

        self.assertEqual(resolve_workload_profile("Gaming").name, "Gaming")
        self.assertEqual(resolve_workload_profile("Productivity").name, "Productivity")
        self.assertEqual(resolve_workload_profile("InvalidProfile").name, "General Purpose")

    def test_b_and_c_gaming_vs_productivity_tradeoff_on_controlled_catalog(self):
        """B & C. At identical Rs 95,000 budget, Gaming favors strong GPU and Productivity favors strong CPU."""
        budget = 95000

        res_gaming = generate_build_recommendation("Gaming", budget, catalog=self.ctrl_catalog, perf_service=self.perf)
        res_prod = generate_build_recommendation("Productivity", budget, catalog=self.ctrl_catalog, perf_service=self.perf)
        res_gen = generate_build_recommendation("General Purpose", budget, catalog=self.ctrl_catalog, perf_service=self.perf)

        # Gaming (0.30 CPU / 0.70 GPU) should pick C_CPU_BAL + C_GPU_HIGH (0 regret within Rs 95,000)
        self.assertEqual(res_gaming["components"]["cpu"]["component_id"], "C_CPU_BAL")
        self.assertEqual(res_gaming["components"]["gpu"]["component_id"], "C_GPU_HIGH")
        self.assertLessEqual(res_gaming["summary"]["total"], budget)

        # Productivity (0.70 CPU / 0.30 GPU) should pick C_CPU_HIGH + C_GPU_BAL (0 regret within Rs 95,000)
        self.assertEqual(res_prod["components"]["cpu"]["component_id"], "C_CPU_HIGH")
        self.assertEqual(res_prod["components"]["gpu"]["component_id"], "C_GPU_BAL")
        self.assertLessEqual(res_prod["summary"]["total"], budget)

        # Verify distinct CPU/GPU selections between Gaming and Productivity
        self.assertNotEqual(
            res_gaming["components"]["cpu"]["component_id"],
            res_prod["components"]["cpu"]["component_id"],
        )
        self.assertNotEqual(
            res_gaming["components"]["gpu"]["component_id"],
            res_prod["components"]["gpu"]["component_id"],
        )
        # General Purpose also stays within budget and selects valid compatible components
        self.assertLessEqual(res_gen["summary"]["total"], budget)
        self.assertEqual(res_gen["summary"]["workloadScore"]["workload_profile"], "General Purpose")

    def test_d_price_change_changes_selection_not_ml_prediction(self):
        """D. Raising GPU_HIGH price excludes it from budget without altering its ML prediction."""
        ctrl_mod = _build_controlled_catalog()
        gpu_high_rec = ctrl_mod.components_lookup["C_GPU_HIGH"]
        pred_before = self.perf.predict_gpu(gpu_high_rec)["score"]

        # Raise C_GPU_HIGH price to Rs 65,000 (cannot fit in Rs 80,000 build with supporting reserve)
        ctrl_mod.prices_lookup["C_GPU_HIGH"][0]["price_inr"] = 65000
        pred_after = self.perf.predict_gpu(gpu_high_rec)["score"]
        self.assertEqual(pred_before, pred_after)

        res = generate_build_recommendation("Gaming", 80000, catalog=ctrl_mod, perf_service=self.perf)
        self.assertNotEqual(res["components"]["gpu"]["component_id"], "C_GPU_HIGH")
        self.assertLessEqual(res["summary"]["total"], 80000)

    def test_e_compatibility_remains_absolute(self):
        """E. Cheaper incompatible AM4 motherboard is never selected for AM5 CPU."""
        res = generate_build_recommendation("Gaming", 80000, catalog=self.ctrl_catalog, perf_service=self.perf)
        self.assertEqual(res["components"]["motherboard"]["component_id"], "C_MB_AM5")
        self.assertNotEqual(res["components"]["motherboard"]["component_id"], "C_MB_AM4_INCOMPAT")

    def test_f_and_h_workload_score_consistency_and_reliability(self):
        """F & H. Final workloadScore matches selected CPU/GPU indices and preserves reliability."""
        res = generate_build_recommendation("Productivity", 80000, catalog=self.ctrl_catalog, perf_service=self.perf)
        ws = res["summary"]["workloadScore"]
        c_idx = res["components"]["cpu"]["mlPrediction"]["performanceIndex"]
        g_idx = res["components"]["gpu"]["mlPrediction"]["performanceIndex"]
        self.assertEqual(ws["overall_performance_score"], round(c_idx * 0.70 + g_idx * 0.30, 1))
        self.assertEqual(ws["normalization_version"], NORMALIZATION_VERSION)
        self.assertIn(ws["reliability_summary"], {"SUPPORTED", "LIMITED EVIDENCE"})

    def test_i_multi_budget_production_catalog(self):
        """I. Multi-budget evaluation on production catalog across Gaming, Productivity, General Purpose."""
        # Below minimum
        low = generate_build_recommendation("Gaming", 15000, catalog=self.prod_catalog, perf_service=self.perf)
        self.assertTrue(low.get("error"))

        # Medium & High budgets
        for b in (85000, 150000):
            for u in ("Gaming", "Productivity", "General Purpose"):
                res = generate_build_recommendation(u, b, catalog=self.prod_catalog, perf_service=self.perf)
                self.assertFalse(res.get("error", False))
                self.assertLessEqual(res["summary"]["total"], b)
                self.assertEqual(res["summary"]["workloadScore"]["workload_profile"], u)

    def test_g_and_j_upgrade_api_persistence_and_exports(self):
        """G & J. Upgrade Mode, API, SQLite persistence, and CSV/PDF exports preserve profile & explanations."""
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
        self.assertEqual(up_data["summary"]["workloadComparison"]["workload_profile"], "Gaming")

        # Retained parts at Rs 0 and installed
        for n in up_data["nodes"]:
            d = n.get("data", {})
            if d.get("kind") == "component" and d.get("upgrade_role") == "retained":
                self.assertEqual(d["price"], 0)
                self.assertEqual(d["availability"], "installed")

        # Persistence & exports
        b_resp = self.client.post("/api/build/recommend", json={"usage": "Productivity", "budget": 150000})
        self.assertEqual(b_resp.status_code, 200)
        b_data = b_resp.json()
        self.assertEqual(b_data["summary"]["workloadScore"]["workload_profile"], "Productivity")

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "phase17.db"
            init_db(db_path)
            save_project({
                "id": "p_phase17_prod",
                "mode": "build",
                "name": "Phase 17 Productivity Build",
                "inputs": {"usage": "Productivity", "budget": 150000},
                "recommendationSnapshot": b_data,
                "nodes": b_data["nodes"],
                "edges": b_data["edges"],
                "summary": b_data["summary"],
            }, db_path=db_path)
            loaded = get_project("p_phase17_prod", db_path=db_path)
            self.assertEqual(loaded["summary"]["workloadScore"]["workload_profile"], "Productivity")
            self.assertIn("Productivity", generate_build_csv(loaded))
            self.assertTrue(generate_build_pdf(loaded).startswith(b"%PDF"))
            self.assertIn("Gaming", generate_upgrade_csv({
                "id": "p_up17", "mode": "upgrade", "name": "Up17",
                "inputs": {"goal": "Better Gaming Performance", "budget": 45000},
                "recommendationSnapshot": up_data,
                "nodes": up_data["nodes"], "edges": up_data["edges"], "summary": up_data["summary"],
            }))


if __name__ == "__main__":
    unittest.main()
