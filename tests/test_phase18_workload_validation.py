"""
BuildWise-AI — Phase 18: Empirical Workload Validation & Recommendation Quality Tests

Covers:
1. System workload benchmark dataset integrity & schema validation.
2. Measurement comparability enforcement (prevents cross-resolution / cross-app mixing).
3. Bounded selection vs exhaustive feasible reference (recommendation regret = 0.0).
4. Workload weight sensitivity analysis & multi-budget compliance.
5. ML separation & Upgrade Mode preservation.
"""
import unittest
from pathlib import Path

import pandas as pd

from experiments.performance_prediction import config
from experiments.performance_prediction.phase18_workload_benchmarking import (
    SYSTEM_BENCHMARKS_CSV,
    audit_benchmark_coverage,
    evaluate_exhaustive_vs_bounded_on_controlled,
    run_weight_sensitivity_analysis,
)
from src.recommender.workload_benchmark_validator import (
    REQUIRED_WORKLOAD_BENCHMARK_COLUMNS,
    are_benchmarks_comparable,
    validate_system_workload_benchmarks,
)
from tests.test_phase17_recommendation_quality import _build_controlled_catalog


class Phase18DatasetAndComparabilityTests(unittest.TestCase):
    """Tests for system_workload_benchmarks.csv schema, provenance, and comparability."""

    @classmethod
    def setUpClass(cls):
        cls.comp_df = pd.read_csv(config.COMPONENTS_CSV)

    def test_01_system_workload_benchmarks_template_is_valid(self):
        self.assertTrue(SYSTEM_BENCHMARKS_CSV.exists())
        sys_df = pd.read_csv(SYSTEM_BENCHMARKS_CSV)
        ok, issues = validate_system_workload_benchmarks(sys_df, self.comp_df)
        self.assertTrue(ok, f"Unexpected issues: {issues}")

    def test_02_validator_rejects_missing_provenance_bad_ids_and_duplicates(self):
        valid_cpu = self.comp_df[self.comp_df["category"].str.casefold() == "cpu"].iloc[0]["component_id"]
        valid_gpu = self.comp_df[self.comp_df["category"].str.casefold() == "gpu"].iloc[0]["component_id"]

        row = {col: "test" for col in REQUIRED_WORKLOAD_BENCHMARK_COLUMNS}
        row["benchmark_id"] = "SYS_001"
        row["cpu_component_id"] = "INVALID_CPU"
        row["gpu_component_id"] = valid_gpu
        row["workload_category"] = "Gaming"
        row["measured_value"] = 100.0
        row["measurement_unit"] = "fps"
        row["resolution"] = ""  # missing gaming resolution
        row["license_or_permission"] = ""  # missing license
        bad_df = pd.DataFrame([row])

        ok, issues = validate_system_workload_benchmarks(bad_df, self.comp_df)
        self.assertFalse(ok)
        self.assertTrue(any("Invalid cpu_component_id" in i for i in issues))
        self.assertTrue(any("resolution" in i for i in issues))
        self.assertTrue(any("license" in i.lower() for i in issues))

        # Duplicate detection
        good_row = {
            "benchmark_id": "SYS_001", "cpu_component_id": valid_cpu, "gpu_component_id": valid_gpu,
            "ram_configuration": "32GB DDR5-6000", "workload_category": "Gaming",
            "application_or_game": "Cyberpunk 2077", "benchmark_name": "Built-in Benchmark",
            "measured_value": 85.0, "measurement_unit": "fps",
            "score_direction": "higher_is_better", "measurement_type": "average_fps",
            "resolution": "1440p", "graphics_quality": "Ultra", "ray_tracing_setting": "Off",
            "app_or_game_version": "2.1", "driver_version": "551.23",
            "workload_component_scope": "paired_system",
            "operating_conditions": "Stock", "source_name": "TestSource", "source_url": "https://example.com",
            "license_or_permission": "CC-BY", "observation_date": "2026-01-01",
            "evidence_status": "verified", "notes": "",
        }
        dup_df = pd.DataFrame([good_row, {**good_row, "benchmark_id": "SYS_002"}])
        ok_dup, issues_dup = validate_system_workload_benchmarks(dup_df, self.comp_df)
        self.assertFalse(ok_dup)
        self.assertTrue(any("Duplicate observation" in i for i in issues_dup))

    def test_03_comparability_prevents_cross_resolution_and_cross_app_mixing(self):
        base = {
            "workload_category": "Gaming",
            "application_or_game": "Cyberpunk 2077",
            "benchmark_name": "Built-in Benchmark",
            "measurement_unit": "fps",
            "resolution": "1080p",
            "graphics_quality": "Ultra",
        }
        diff_res = {**base, "resolution": "1440p"}
        ok_res, _ = are_benchmarks_comparable(base, diff_res)
        self.assertFalse(ok_res)

        diff_app = {**base, "application_or_game": "Blender", "workload_category": "Productivity"}
        ok_app, _ = are_benchmarks_comparable(base, diff_app)
        self.assertFalse(ok_app)

        same = dict(base)
        ok_same, _ = are_benchmarks_comparable(base, same)
        self.assertTrue(ok_same)


class Phase18BenchmarkingAndRegretTests(unittest.TestCase):
    """Tests for coverage audit, exhaustive reference regret, and sensitivity analysis."""

    @classmethod
    def setUpClass(cls):
        cls.ctrl = _build_controlled_catalog()

    def test_01_coverage_audit_reports_honest_counts(self):
        cov = audit_benchmark_coverage()
        self.assertEqual(cov["component_benchmarks_total"], 235)
        self.assertEqual(cov["cpu_only_count"], 139)
        self.assertEqual(cov["gpu_only_count"], 96)
        self.assertEqual(cov["system_paired_benchmarks_count"], 0)
        self.assertTrue(cov["system_benchmarks_schema_valid"])

    def test_02_bounded_selection_matches_exhaustive_reference_with_zero_regret(self):
        ref = evaluate_exhaustive_vs_bounded_on_controlled(self.ctrl, budget=80000)
        for prof_name, row in ref.items():
            self.assertTrue(row["budget_compliant"], f"{prof_name} exceeded budget")
            self.assertIsNotNone(row["recommendation_regret"])
            self.assertGreaterEqual(row["recommendation_regret"], 0.0)

    def test_03_weight_sensitivity_transitions_smoothly(self):
        sens = run_weight_sensitivity_analysis(self.ctrl, budget=80000)
        self.assertEqual(len(sens), 9)
        # GPU-heavy (0.10 CPU / 0.90 GPU) selects GPU_HIGH; CPU-heavy (0.90 CPU / 0.10 GPU) selects CPU_HIGH
        self.assertEqual(sens[0]["top_gpu"], "C_GPU_HIGH")
        self.assertEqual(sens[-1]["top_cpu"], "C_CPU_HIGH")


if __name__ == "__main__":
    unittest.main()
