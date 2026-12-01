"""
BuildWise-AI — Phase 30: Dynamic Exclusion of Unpriced Components Tests
"""

import hashlib
import unittest
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from src.api.main import app
from src.recommender.catalog_data import CatalogService
from src.recommender.staged_recommender import (
    _get_priced_catalog,
    generate_build_recommendation,
    generate_upgrade_recommendation,
    replace_component_in_workflow,
)

ROOT = Path(__file__).resolve().parent.parent


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class UnpricedComponentExclusionTests(unittest.TestCase):
    """Tests ensuring components without valid INR price observations are excluded from browsing & purchases."""

    @classmethod
    def setUpClass(cls) -> None:
        CatalogService._instance = None
        cls.catalog = CatalogService.get_instance()
        cls.client = TestClient(app)

        comp_df = pd.read_csv(ROOT / "data" / "components.csv")
        prices_df = pd.read_csv(ROOT / "data" / "prices.csv")
        valid_prices = prices_df[pd.to_numeric(prices_df["price_inr"], errors="coerce") > 0]
        cls.expected_total = len(comp_df)
        cls.expected_priced_ids = set(valid_prices["component_id"].astype(str).str.strip())
        cls.expected_unpriced_ids = (
            set(comp_df["component_id"].astype(str).str.strip()) - cls.expected_priced_ids
        )

        arch_comp = pd.read_csv(ROOT / "archive" / "catalog_excluded" / "components_excluded.csv")
        arch_prices = pd.read_csv(ROOT / "archive" / "catalog_excluded" / "prices_excluded.csv")
        all_valid_prices = pd.concat([prices_df, arch_prices], ignore_index=True)
        all_valid_prices = all_valid_prices[pd.to_numeric(all_valid_prices["price_inr"], errors="coerce") > 0]
        cls.archived_unpriced_ids = (
            set(arch_comp["component_id"].astype(str).str.strip())
            - set(all_valid_prices["component_id"].astype(str).str.strip())
        )

    def test_01_dynamic_unpriced_identification_and_summary_counts(self) -> None:
        # Phase 31 operational catalog contains 0 unpriced components (all 107 unpriced are archived)
        unpriced_ids = self.catalog.get_unpriced_component_ids()
        self.assertEqual(unpriced_ids, set())
        self.assertEqual(len(self.archived_unpriced_ids), 107)

        res = self.client.get("/api/catalog/summary")
        self.assertEqual(res.status_code, 200)
        summary = res.json()

        self.assertEqual(summary["components_count"], 1072)
        self.assertEqual(summary["priced_components_count"], 1072)
        self.assertEqual(summary["prices_count"], 1131)
        for removed_key in (
            "browsable_components_count",
            "hidden_components_count",
            "discontinued_components_count",
            "unpriced_components_count",
            "hidden_unpriced_components_count",
            "hidden_non_discontinued_unpriced_count",
        ):
            self.assertNotIn(removed_key, summary)

    def test_02_default_catalog_browsing_excludes_unpriced_and_preserves_unavailable(self) -> None:
        categories = self.catalog.df_components["category"].str.casefold().unique()
        browsed_ids = set()
        for cat in categories:
            res = self.client.get(
                "/api/catalog/components",
                params={"category": cat, "limit": 200},
            )
            self.assertEqual(res.status_code, 200)
            items = res.json()
            for item in items:
                browsed_ids.add(item["component_id"])
                self.assertIsNotNone(item["price"])
                self.assertGreater(item["price"], 0)
                self.assertNotEqual(item["lifecycle_status"], "DISCONTINUED")

        # Zero archived/unpriced components appear in default browsing
        self.assertEqual(browsed_ids & self.archived_unpriced_ids, set())

        # Excluded non-discontinued unpriced component stays absent from API browsing
        sample_non_disc_unpriced = "CAND_CPU_114"
        res_hidden = self.client.get(
            "/api/catalog/components", params={"query": sample_non_disc_unpriced}
        )
        self.assertEqual(res_hidden.status_code, 200)
        self.assertEqual(res_hidden.json(), [])

        # Even if legacy query param is passed, excluded components are not browsable
        res_ignored = self.client.get(
            "/api/catalog/components",
            params={"query": sample_non_disc_unpriced, "include_unpriced": "true"},
        )
        self.assertEqual(res_ignored.status_code, 200)
        self.assertEqual(res_ignored.json(), [])

        # Unavailable-stock components WITH valid prices stay visible in default browsing
        res_unavail = self.client.get("/api/catalog/components", params={"query": "mb-b650-tomahawk"})
        self.assertEqual(res_unavail.status_code, 200)
        self.assertEqual(len(res_unavail.json()), 1)
        self.assertGreater(res_unavail.json()[0]["price"], 0)
        self.assertEqual(res_unavail.json()[0]["availability"], "unavailable")

        # Unknown-availability components WITH a valid price are likewise NOT excluded
        sample_unavail_cid = "mb-b650-tomahawk"
        orig_entries = self.catalog.prices_lookup[sample_unavail_cid]
        try:
            self.catalog.prices_lookup[sample_unavail_cid] = [
                {**orig_entries[0], "availability": "unknown"}
            ]
            self.assertTrue(self.catalog.has_valid_price(sample_unavail_cid))
            res_unk_avail = self.client.get(
                "/api/catalog/components", params={"query": sample_unavail_cid}
            )
            self.assertEqual(res_unk_avail.status_code, 200)
            self.assertEqual(len(res_unk_avail.json()), 1)
            self.assertGreater(res_unk_avail.json()[0]["price"], 0)
            self.assertEqual(res_unk_avail.json()[0]["availability"], "unknown")
        finally:
            self.catalog.prices_lookup[sample_unavail_cid] = orig_entries

    def test_03_build_mode_and_purchase_candidates_exclude_unpriced_keep_unavailable(self) -> None:
        all_priced_eligible = set()
        for cat in ("cpu", "gpu", "motherboard", "ram", "storage", "psu", "cooler", "case"):
            items = _get_priced_catalog(self.catalog, cat)
            for item in items:
                cid = item["component_id"]
                all_priced_eligible.add(cid)
                self.assertNotIn(cid, self.expected_unpriced_ids)
                self.assertGreater(item["price"], 0)
                self.assertNotEqual(item["lifecycleStatus"], "DISCONTINUED")
                self.assertEqual(item["indianMarketStatus"], "VERIFIED_INDIAN_LISTING")

        # Validly priced ACTIVE + VERIFIED_INDIAN_LISTING component with unavailable stock stays eligible
        self.assertIn("mb-b650-tomahawk", all_priced_eligible)

        for usage, budget in [("Gaming", 85000), ("Productivity", 95000), ("General Purpose", 60000)]:
            rec = generate_build_recommendation(usage, budget)
            for cat, comp in rec["components"].items():
                cid = comp["component_id"]
                self.assertNotIn(cid, self.expected_unpriced_ids, f"{cat} {cid} is unpriced")
                self.assertGreater(comp["price"], 0)
                for alt in comp.get("alternatives", []):
                    self.assertNotIn(alt["id"], self.expected_unpriced_ids)
                    self.assertGreater(alt["price"], 0)

    def test_04_manual_replacement_blocks_unpriced_components(self) -> None:
        build = generate_build_recommendation("Gaming", 85000)
        sample_unpriced_cpu = "CAND_CPU_114"
        with self.assertRaises(ValueError):
            replace_component_in_workflow(build, "cpu", sample_unpriced_cpu)

        proj = self.client.post("/api/build/recommend", json={"usage": "Gaming", "budget": 85000}).json()
        res_api = self.client.post(
            f"/api/workflow/{proj['id']}/replace-component",
            json={"category": "cpu", "new_component_id": sample_unpriced_cpu},
        )
        self.assertEqual(res_api.status_code, 400)
        self.assertIn("not found", res_api.json()["detail"].lower())

    def test_05_unpriced_installed_hardware_preserved_in_upgrade_mode_and_csvs_untouched(self) -> None:
        # Archived unpriced installed CPU (CAND_CPU_114) stays selectable & retained at ₹0 in Upgrade Mode
        unpriced_cpu_id = "CAND_CPU_114"
        unpriced_cpu = (
            self.catalog.df_archived_components[
                self.catalog.df_archived_components["component_id"] == unpriced_cpu_id
            ]
            .iloc[0]
            .to_dict()
        )
        cpu_name = f"{unpriced_cpu['brand']} {unpriced_cpu['model']}".strip()

        up = generate_upgrade_recommendation(
            existing_hardware={
                "cpu": cpu_name,
                "gpu": "AMD Radeon RX 580 8GB",
                "motherboard": "MSI B450 TOMAHAWK",
                "ram": "Corsair Vengeance LPX 16GB DDR4-3200",
                "psu": "Corsair CV450 450W",
            },
            budget_inr=45000,
            goal="Better Gaming Performance",
        )
        cpu_node = next(n for n in up["nodes"] if n["id"] == "n-cpu")["data"]
        self.assertEqual(cpu_node["componentId"], unpriced_cpu_id)
        self.assertEqual(cpu_node["price"], 0)
        self.assertEqual(cpu_node["availability"], "installed")

        gpu_node = next(n for n in up["nodes"] if n["id"] == "n-gpu")["data"]
        self.assertNotIn(gpu_node["componentId"], self.archived_unpriced_ids)
        self.assertGreater(gpu_node["price"], 0)

        # Phase 31 production CSV datasets & archive integrity
        self.assertEqual(
            _sha256(ROOT / "data" / "components.csv"),
            "271c817fcc63ae3dd777ed6b35f7acfa5f76f9a9b796a6cddd2fd28096f93615",
        )
        self.assertEqual(
            _sha256(ROOT / "data" / "prices.csv"),
            "fe5f148e4a3481ffec1eda4248db6e98140dcedef6f14fac85558c32ddb8b262",
        )
        self.assertEqual(
            _sha256(ROOT / "data" / "benchmarks.csv"),
            "c6364c3d2e22c1f4e595b7e19f08d9b30e52cd0053568c0a10e2aad9d4967728",
        )


if __name__ == "__main__":
    unittest.main()
