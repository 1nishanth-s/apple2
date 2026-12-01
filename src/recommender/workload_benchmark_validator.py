"""
BuildWise-AI — Phase 18/19: Complete-System Workload Benchmark Schema, Import & Comparability Validator

Validates `data/system_workload_benchmarks.csv` for:
- Required 24-column schema and unique benchmark_id
- Valid CPU and GPU component_id references against data/components.csv
- Valid numeric measured_value, measurement_unit, score_direction, measurement_type, and workload_component_scope
- Complete source provenance, license_or_permission, and evidence_status == 'verified'
- Duplicate observation detection (same hardware, condition, and source)
- Strict comparability grouping (never mixing resolutions, RT settings, avg FPS vs 1% lows,
  app versions, or CPU vs GPU execution modes)
- Staged import gate (`validate_import_batch`) separating approved, pending, and rejected records
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

REQUIRED_WORKLOAD_BENCHMARK_COLUMNS = [
    "benchmark_id",
    "cpu_component_id",
    "gpu_component_id",
    "ram_configuration",
    "workload_category",
    "application_or_game",
    "benchmark_name",
    "measured_value",
    "measurement_unit",
    "score_direction",
    "measurement_type",
    "resolution",
    "graphics_quality",
    "ray_tracing_setting",
    "app_or_game_version",
    "driver_version",
    "workload_component_scope",
    "operating_conditions",
    "source_name",
    "source_url",
    "observation_date",
    "license_or_permission",
    "evidence_status",
    "notes",
]

VALID_WORKLOAD_CATEGORIES = {"Gaming", "Productivity", "General Purpose"}
VALID_UNITS = {"fps", "samples_per_min", "seconds", "pts", "frames_per_sec"}
VALID_SCORE_DIRECTIONS = {"higher_is_better", "lower_is_better"}
VALID_EVIDENCE_STATUSES = {"verified", "pending_review", "rejected"}
VALID_COMPONENT_SCOPES = {"paired_system", "cpu_render", "gpu_render", "hybrid_cpu_gpu"}


def _clean_str(val: Any) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    s = str(val).strip()
    return "" if s.lower() == "nan" else s


def validate_system_workload_benchmarks(
    benchmarks_df: pd.DataFrame,
    components_df: Optional[pd.DataFrame] = None,
    require_verified_only: bool = True,
) -> Tuple[bool, List[str]]:
    """
    Validates a complete-system workload benchmark DataFrame.
    An empty DataFrame with valid columns is structurally valid (0 observations).
    When require_verified_only=True, only 'verified' records with clear licenses are permitted.
    """
    issues: List[str] = []

    missing_cols = [c for c in REQUIRED_WORKLOAD_BENCHMARK_COLUMNS if c not in benchmarks_df.columns]
    if missing_cols:
        issues.append(f"Missing required columns: {missing_cols}")
        return False, issues

    if benchmarks_df.empty:
        return True, []

    if benchmarks_df["benchmark_id"].isna().any() or (benchmarks_df["benchmark_id"].astype(str).str.strip() == "").any():
        issues.append("Empty benchmark_id found.")
    if benchmarks_df["benchmark_id"].duplicated().any():
        dups = benchmarks_df[benchmarks_df["benchmark_id"].duplicated()]["benchmark_id"].tolist()
        issues.append(f"Duplicate benchmark_id values: {dups}")

    valid_cpu_ids = set()
    valid_gpu_ids = set()
    if components_df is not None and not components_df.empty:
        valid_cpu_ids = set(
            components_df[components_df["category"].str.casefold() == "cpu"]["component_id"].astype(str)
        )
        valid_gpu_ids = set(
            components_df[components_df["category"].str.casefold() == "gpu"]["component_id"].astype(str)
        )

    seen_conditions = set()
    for _, row in benchmarks_df.iterrows():
        bid = _clean_str(row["benchmark_id"])
        cpu_id = _clean_str(row["cpu_component_id"])
        gpu_id = _clean_str(row["gpu_component_id"])
        cat = _clean_str(row["workload_category"])
        app_name = _clean_str(row["application_or_game"])
        b_name = _clean_str(row["benchmark_name"])
        unit = _clean_str(row["measurement_unit"]).lower()
        direction = _clean_str(row["score_direction"]).lower()
        m_type = _clean_str(row["measurement_type"]).lower()
        res = _clean_str(row["resolution"])
        qual = _clean_str(row["graphics_quality"])
        rt = _clean_str(row["ray_tracing_setting"])
        app_ver = _clean_str(row["app_or_game_version"])
        scope = _clean_str(row["workload_component_scope"]).lower()
        src_name = _clean_str(row["source_name"])
        src_url = _clean_str(row["source_url"])
        lic = _clean_str(row["license_or_permission"])
        ev_status = _clean_str(row["evidence_status"]).lower()

        if not cpu_id or not gpu_id:
            issues.append(f"[{bid}] Both cpu_component_id and gpu_component_id are required.")
        if valid_cpu_ids and cpu_id not in valid_cpu_ids:
            issues.append(f"[{bid}] Invalid cpu_component_id '{cpu_id}'.")
        if valid_gpu_ids and gpu_id not in valid_gpu_ids:
            issues.append(f"[{bid}] Invalid gpu_component_id '{gpu_id}'.")

        if cat not in VALID_WORKLOAD_CATEGORIES:
            issues.append(f"[{bid}] Invalid workload_category '{cat}'.")

        try:
            val = float(row["measured_value"])
            if not pd.notna(val) or val <= 0:
                issues.append(f"[{bid}] measured_value must be finite and positive.")
        except (TypeError, ValueError):
            issues.append(f"[{bid}] Non-numeric measured_value '{row['measured_value']}'.")

        if unit not in VALID_UNITS:
            issues.append(f"[{bid}] Unsupported measurement_unit '{unit}'.")
        if direction not in VALID_SCORE_DIRECTIONS:
            issues.append(f"[{bid}] Invalid score_direction '{direction}'.")
        if not m_type:
            issues.append(f"[{bid}] Missing measurement_type.")
        if scope not in VALID_COMPONENT_SCOPES:
            issues.append(f"[{bid}] Invalid workload_component_scope '{scope}'.")

        if cat == "Gaming":
            if not res or not qual or not rt:
                issues.append(f"[{bid}] Gaming benchmark requires resolution, graphics_quality, and ray_tracing_setting.")
        if cat == "Productivity" and not app_ver:
            issues.append(f"[{bid}] Productivity benchmark requires app_or_game_version.")

        if not src_name or not src_url:
            issues.append(f"[{bid}] Missing source_name or source_url provenance.")
        if not lic or lic.lower() in ("unclear", "unknown", "pending_permission"):
            issues.append(f"[{bid}] License/permission '{lic}' is not cleared for import.")
        if ev_status not in VALID_EVIDENCE_STATUSES:
            issues.append(f"[{bid}] Invalid evidence_status '{ev_status}'.")
        elif require_verified_only and ev_status != "verified":
            issues.append(f"[{bid}] Unverified record (evidence_status='{ev_status}') cannot enter production dataset.")

        cond_key = (cpu_id, gpu_id, cat, app_name, b_name, app_ver, res, qual, rt, m_type, scope, src_url)
        if cond_key in seen_conditions:
            issues.append(f"[{bid}] Duplicate observation for identical hardware/condition/source.")
        seen_conditions.add(cond_key)

    return len(issues) == 0, issues


def get_comparability_group_key(rec: Dict[str, Any]) -> Tuple[str, ...]:
    """Builds an explicit comparability group key so non-equivalent tests are never mixed."""
    cat = _clean_str(rec.get("workload_category")).casefold()
    app = _clean_str(rec.get("application_or_game")).casefold()
    ver = _clean_str(rec.get("app_or_game_version")).casefold()
    bname = _clean_str(rec.get("benchmark_name")).casefold()
    unit = _clean_str(rec.get("measurement_unit")).casefold()
    mtype = _clean_str(rec.get("measurement_type")).casefold()
    scope = _clean_str(rec.get("workload_component_scope")).casefold()

    if cat == "gaming":
        res = _clean_str(rec.get("resolution")).casefold()
        qual = _clean_str(rec.get("graphics_quality")).casefold()
        rt = _clean_str(rec.get("ray_tracing_setting")).casefold()
        return (cat, app, ver, res, qual, rt, mtype, unit)
    return (cat, app, ver, bname, scope, mtype, unit)


def are_benchmarks_comparable(rec_a: Dict[str, Any], rec_b: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Checks whether two complete-system benchmark records belong to the same comparability group.
    Prevents mixing resolutions, RT settings, avg FPS vs 1% lows, app versions, or CPU vs GPU scopes.
    """
    key_a = get_comparability_group_key(rec_a)
    key_b = get_comparability_group_key(rec_b)
    if key_a != key_b:
        return False, f"Incompatible comparability groups: {key_a} != {key_b}"
    return True, "Comparable test conditions."


def validate_import_batch(
    candidate_df: pd.DataFrame,
    components_df: Optional[pd.DataFrame] = None,
) -> Dict[str, Any]:
    """
    Staged import gate: separates candidate records into approved, pending, and rejected
    so unverified or unclear-license observations cannot enter data/system_workload_benchmarks.csv.
    """
    approved_rows = []
    pending_rows = []
    rejected_rows = []

    for idx, row in candidate_df.iterrows():
        ev_status = _clean_str(row.get("evidence_status")).lower()
        lic = _clean_str(row.get("license_or_permission")).lower()
        single_df = pd.DataFrame([row])
        ok, issues = validate_system_workload_benchmarks(single_df, components_df, require_verified_only=True)

        if ok:
            approved_rows.append(row.to_dict())
        elif ev_status == "pending_review" or lic in ("pending_permission", "unclear"):
            pending_rows.append({"row": row.to_dict(), "reasons": issues})
        else:
            rejected_rows.append({"row": row.to_dict(), "reasons": issues})

    return {
        "approved": approved_rows,
        "pending": pending_rows,
        "rejected": rejected_rows,
    }
