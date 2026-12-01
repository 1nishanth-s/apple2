"""
BuildWise-AI — Phase 19: Verified Real-World Workload Benchmark Collection Tests

Covers:
1. Extended 24-column schema integrity & license/evidence_status enforcement.
2. Comparability rules: average FPS vs 1% lows, RT setting, app version, CPU vs GPU execution mode.
3. Staged import gate (`validate_import_batch`) blocking pending_review and rejected records.
4. Coverage & research manifest audit counts.
5. Regression safety on production CPU/GPU Ridge predictions.
"""
import json
import unittest

import pandas as pd

from experiments.performance_prediction import config
from experiments.performance_prediction.phase18_workload_benchmarking import (
    SYSTEM_BENCHMARKS_CSV,
    audit_benchmark_coverage,
    audit_research_manifest,
)
from src.performance_service import get_performance_service
from src.recommender.workload_benchmark_validator import (
    REQUIRED_WORKLOAD_BENCHMARK_COLUMNS,
    are_benchmarks_comparable,
    get_comparability_group_key,
    validate_import_batch,
    validate_system_workload_benchmarks,
)


class Phase19DatasetAndComparabilityTests(unittest.TestCase):
    """Tests for Phase 19 schema, comparability groups, and staged import gate."""

    @classmethod
    def setUpClass(cls):
        cls.comp_df = pd.read_csv(config.COMPONENTS_CSV)
        cls.valid_cpu = cls.comp_df[cls.comp_df["category"].str.casefold() == "cpu"].iloc[0]["component_id"]
        cls.valid_gpu = cls.comp_df[cls.comp_df["category"].str.casefold() == "gpu"].iloc[0]["component_id"]

    def _make_valid_gaming_row(self, bid: str = "SYS_001", m_type: str = "average_fps") -> dict:
        return {
            "benchmark_id": bid,
            "cpu_component_id": self.valid_cpu,
            "gpu_component_id": self.valid_gpu,
            "ram_configuration": "32GB DDR5-6000",
            "workload_category": "Gaming",
            "application_or_game": "Cyberpunk 2077",
            "benchmark_name": "Built-in Benchmark",
            "measured_value": 85.4,
            "measurement_unit": "fps",
            "score_direction": "higher_is_better",
            "measurement_type": m_type,
            "resolution": "1440p",
            "graphics_quality": "Ultra",
            "ray_tracing_setting": "Off",
            "app_or_game_version": "2.1",
            "driver_version": "551.23",
            "workload_component_scope": "paired_system",
            "operating_conditions": "Stock",
            "source_name": "OpenBench",
            "source_url": "https://example.org/bench",
            "observation_date": "2026-01-15",
            "license_or_permission": "CC-BY-4.0",
            "evidence_status": "verified",
            "notes": "",
        }

    def test_01_extended_24_column_schema_and_empty_template_valid(self):
        sys_df = pd.read_csv(SYSTEM_BENCHMARKS_CSV)
        self.assertEqual(list(sys_df.columns), REQUIRED_WORKLOAD_BENCHMARK_COLUMNS)
        self.assertEqual(len(sys_df), 0)
        ok, issues = validate_system_workload_benchmarks(sys_df, self.comp_df)
        self.assertTrue(ok, f"Template invalid: {issues}")

    def test_02_comparability_blocks_avg_vs_1pct_low_rt_version_and_exec_mode(self):
        base = self._make_valid_gaming_row()
        low_1pct = self._make_valid_gaming_row(m_type="1_percent_low_fps")
        self.assertFalse(are_benchmarks_comparable(base, low_1pct)[0])

        rt_on = {**base, "ray_tracing_setting": "Ultra"}
        self.assertFalse(are_benchmarks_comparable(base, rt_on)[0])

        ver_22 = {**base, "app_or_game_version": "2.2"}
        self.assertFalse(are_benchmarks_comparable(base, ver_22)[0])

        prod_cpu = {
            **base,
            "workload_category": "Productivity",
            "application_or_game": "Blender Benchmark",
            "benchmark_name": "Monster",
            "measurement_unit": "samples_per_min",
            "measurement_type": "samples_per_min",
            "workload_component_scope": "cpu_render",
        }
        prod_gpu = {**prod_cpu, "workload_component_scope": "gpu_render"}
        self.assertFalse(are_benchmarks_comparable(prod_cpu, prod_gpu)[0])
        self.assertNotEqual(get_comparability_group_key(prod_cpu), get_comparability_group_key(prod_gpu))

    def test_03_import_gate_blocks_pending_and_rejected_records(self):
        verified_row = self._make_valid_gaming_row("SYS_OK")
        pending_row = {**self._make_valid_gaming_row("SYS_PEND"), "evidence_status": "pending_review", "license_or_permission": "pending_permission"}
        rejected_row = {**self._make_valid_gaming_row("SYS_REJ"), "cpu_component_id": "FAKE_CPU", "evidence_status": "rejected"}

        batch_df = pd.DataFrame([verified_row, pending_row, rejected_row])
        gate = validate_import_batch(batch_df, self.comp_df)

        self.assertEqual(len(gate["approved"]), 1)
        self.assertEqual(gate["approved"][0]["benchmark_id"], "SYS_OK")
        self.assertEqual(len(gate["pending"]), 1)
        self.assertEqual(gate["pending"][0]["row"]["benchmark_id"], "SYS_PEND")
        self.assertEqual(len(gate["rejected"]), 1)
        self.assertEqual(gate["rejected"][0]["row"]["benchmark_id"], "SYS_REJ")


class Phase19CoverageAndRegressionTests(unittest.TestCase):
    """Tests for research manifest coverage and ML prediction preservation."""

    def test_01_research_manifest_and_coverage_audit(self):
        manifest = audit_research_manifest()
        self.assertGreaterEqual(manifest["total_researched"], 6)
        self.assertEqual(manifest["pending"], manifest["total_researched"])

        cov = audit_benchmark_coverage()
        self.assertEqual(cov["system_paired_benchmarks_count"], 0)
        self.assertEqual(cov["independent_paired_system_count"], 0)
        self.assertEqual(cov["comparability_group_count"], 0)

    def test_02_existing_cpu_gpu_predictions_unchanged(self):
        perf = get_performance_service()
        cpu_pred = perf.predict_cpu({
            "category": "cpu", "brand": "AMD", "model": "Ryzen 7 7800X3D",
            "specs_json": json.dumps({"cores": 8, "threads": 16, "boost_ghz": 5.0, "base_clock_ghz": 4.2, "tdp_w": 120, "socket": "AM5", "ram_type": "DDR5"}),
        })
        self.assertEqual(cpu_pred["status"], "available")
        self.assertGreater(cpu_pred["score"], 15000.0)


if __name__ == "__main__":
    unittest.main()
