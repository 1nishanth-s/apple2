"""
BuildWise-AI — Phase 22: Catalog Market Status & Recommendation Eligibility Tests
"""
import unittest
from pathlib import Path

import pandas as pd

from src.performance_service import get_performance_service
from src.recommender.catalog_data import CatalogService, choose_best_price
from src.recommender.staged_recommender import (
    _enrich_component_metadata,
    _get_priced_catalog,
    generate_build_recommendation,
    generate_upgrade_recommendation,
    replace_component_in_workflow,
    validate_full_build,
)
from src.validator import load_and_validate


class Phase22MarketEligibilityTests(unittest.TestCase):
    """Tests for Phase 22 lifecycle, Indian market status, and eligibility rules."""

    @classmethod
    def setUpClass(cls):
        CatalogService._instance = None
        cls.catalog = CatalogService.get_instance()
        cls.perf = get_performance_service()
        cls.comp_df, cls.prices_df, cls.issues = load_and_validate("data")

    def test_01_market_status_metadata_valid_and_non_fabricated(self):
        self.assertEqual(self.issues, [])
        ms_path = Path("data/component_market_status.csv")
        self.assertTrue(ms_path.exists())
        ms_df = pd.read_csv(ms_path)
        self.assertEqual(len(ms_df), 1072)
        self.assertFalse((ms_df["lifecycle_status"] == "DISCONTINUED").any())

        # Current-gen unavailable items must NOT be marked DISCONTINUED
        for cid in ["mb-b650-tomahawk", "gpu-nvidia-asus-tuf-rtx5080-o16g", "amd-ryzen-5-8600g"]:
            st = self.catalog.get_market_status(cid)
            self.assertEqual(st["lifecycle_status"], "ACTIVE")
            self.assertEqual(st["indian_market_status"], "VERIFIED_INDIAN_LISTING")

        # Excluded pending verification item preserved in archive
        self.assertIsNone(self.catalog.get_component("gpu-rtx-5080-fe"))
        fe = self.catalog.get_market_status("gpu-rtx-5080-fe")
        self.assertEqual(fe["lifecycle_status"], "ACTIVE")
        self.assertEqual(fe["indian_market_status"], "PENDING_VERIFICATION")

    def test_02_discontinued_excluded_from_build_mode_and_default_candidates(self):
        discontinued_cpus = {c["component_id"] for c in _get_priced_catalog(self.catalog, "cpu", exclude_discontinued=True)}
        self.assertNotIn("CAND_CPU_051", discontinued_cpus)  # i7-8700K
        self.assertNotIn("CAND_CPU_020", discontinued_cpus)  # Ryzen 5 3500

        build = generate_build_recommendation("Gaming", 85000)
        for cat, comp in build["components"].items():
            cid = comp["component_id"]
            st = self.catalog.get_market_status(cid)
            self.assertNotEqual(st["lifecycle_status"], "DISCONTINUED", f"{cat} {cid} should not be DISCONTINUED")
            self.assertEqual(st["indian_market_status"], "VERIFIED_INDIAN_LISTING")

    def test_03_discontinued_existing_retained_in_upgrade_mode_at_zero_cost(self):
        # Existing discontinued CPU (Ryzen 5 3500) + discontinued GPU (RX 580 8GB)
        existing = {
            "cpu": "AMD Ryzen 5 3500",
            "motherboard": "Gigabyte B550 AORUS ELITE",
            "ram": "Corsair Vengeance LPX 16GB DDR4-3200",
            "gpu": "AMD Radeon RX 580 8GB",
            "storage": "WD Black SN850X 2TB",
            "psu": "Corsair RM750x",
            "case": "NZXT H5 Flow",
            "cooler": "DeepCool AK400",
        }
        res = generate_upgrade_recommendation(existing, 45000, "Better Gaming Performance")
        cpu_node = next(n for n in res["nodes"] if n["id"] == "n-cpu")["data"]
        self.assertEqual(cpu_node["componentId"], "CAND_CPU_020")
        self.assertEqual(cpu_node["price"], 0)
        self.assertEqual(cpu_node["availability"], "installed")
        self.assertEqual(cpu_node["lifecycleStatus"], "DISCONTINUED")

        # Replacement GPU must NOT be discontinued
        gpu_node = next(n for n in res["nodes"] if n["id"] == "n-gpu")["data"]
        self.assertNotEqual(gpu_node["lifecycleStatus"], "DISCONTINUED")
        comp_nodes = [n["data"] for n in res["nodes"] if n["data"].get("kind") == "component"]
        self.assertEqual(res["summary"]["total"], sum(d.get("price", 0) or 0 for d in comp_nodes))

    def test_04_no_verified_indian_listing_and_pending_warnings(self):
        arch_by_id = {
            r["component_id"]: r.to_dict()
            for _, r in self.catalog.df_archived_components.iterrows()
        }
        p41 = arch_by_id["CAND_STORAGE_062"]
        enriched_p41 = _enrich_component_metadata(p41, self.catalog, self.perf)
        self.assertEqual(enriched_p41["indianMarketStatus"], "NO_VERIFIED_INDIAN_LISTING")
        self.assertIn("No verified Indian retail listing", enriched_p41["marketStatusWarning"])

        fe = arch_by_id["gpu-rtx-5080-fe"]
        enriched_fe = _enrich_component_metadata(fe, self.catalog, self.perf)
        self.assertEqual(enriched_fe["indianMarketStatus"], "PENDING_VERIFICATION")
        self.assertIn("pending", enriched_fe["marketStatusWarning"].lower())

    def test_05_multiple_sellers_different_availability_and_historical_preservation(self):
        entries = self.catalog.prices_lookup["samsung-9100-pro-4tb"]
        self.assertGreaterEqual(len(entries), 2)
        avails = {e["availability"] for e in entries}
        self.assertIn("available", avails)
        self.assertIn("unavailable", avails)

        best = choose_best_price("samsung-9100-pro-4tb", self.catalog.prices_lookup, prefer_available=True)
        self.assertEqual(best["availability"], "available")
        self.assertEqual(best["seller"], "MD Computers")

    def test_06_unknown_availability_planning_estimate(self):
        entries = self.catalog.prices_lookup["psu-750w-gold"]
        planning = [e for e in entries if e["price_type"] == "planning_estimate"]
        self.assertEqual(len(planning), 1)
        self.assertEqual(planning[0]["availability"], "unknown")

    def test_07_compatibility_independent_and_discontinued_replacement_blocked(self):
        build = generate_build_recommendation("Gaming", 85000)
        # Discontinued RTX 3070 Ti TUF (CAND_GPU_077) cannot be manually chosen as a replacement
        with self.assertRaises(ValueError):
            replace_component_in_workflow(build, "gpu", "CAND_GPU_077")

        # Historical metadata enrichment & compatibility remain independent of market status
        comp_077 = (
            self.catalog.df_archived_components[
                self.catalog.df_archived_components["component_id"] == "CAND_GPU_077"
            ]
            .iloc[0]
            .to_dict()
        )
        enriched_077 = _enrich_component_metadata(comp_077, self.catalog, self.perf)
        self.assertEqual(enriched_077["lifecycleStatus"], "DISCONTINUED")
        self.assertEqual(enriched_077["availability"], "unknown")
        self.assertIn("Discontinued/legacy", enriched_077["marketStatusWarning"])

        historical_build = dict(build["components"])
        historical_build["gpu"] = enriched_077
        compat = validate_full_build(historical_build)
        self.assertIn(compat["status"], {"compatible", "incompatible", "unknown"})


if __name__ == "__main__":
    unittest.main()
