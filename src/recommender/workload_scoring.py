"""
BuildWise-AI — Phase 16: Workload-Aware Performance Scoring & Normalization

Provides:
1. Independent, reproducible 0–100 normalization of CPU (Cinebench R23 Multi-Core)
   and GPU (3DMark Time Spy Graphics) benchmark predictions using p05–p95
   clipped reference distributions (preventing extreme workstation outliers from
   distorting mainstream hardware scales).
2. Centrally configured, validated Workload Profiles:
   - Gaming (CPU 0.30 / GPU 0.70)
   - Productivity (CPU 0.70 / GPU 0.30)
   - General Purpose (CPU 0.50 / GPU 0.50)
3. Overall Workload Performance Score calculation integrating Phase 14 reliability
   classifications without fabricating missing scores or confidence percentages.
4. Upgrade Mode before-vs-after workload score comparison.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from experiments.performance_prediction import config

NORMALIZATION_VERSION = "v1.1-p05-p95-clipped"

# Versioned reference bounds preserving historical comparability:
# - v1.0-p05-p95-clipped (Phase 16 baseline):
#     CPU (n=180): p05=3641.5, p95=41034.7
#     GPU (n=57):  p05=7764.0, p95=28649.6
# - v1.1-p05-p95-clipped (Phase 26 recalibrated after Phases 24 & 25 expansion):
#     CPU (n=208, 11 sockets): p05=3539.5, p95=43495.5
#     GPU (n=96, 38 dies):     p05=3541.8, p95=29669.2 (resolves entry/budget <7,764 compression)
NORMALIZATION_HISTORY: Dict[str, Dict[str, Dict[str, float]]] = {
    "v1.0-p05-p95-clipped": {
        "cpu": {"p05": 3641.5, "p95": 41034.7, "sample_count": 180},
        "gpu": {"p05": 7764.0, "p95": 28649.6, "sample_count": 57},
    },
    "v1.1-p05-p95-clipped": {
        "cpu": {"p05": 3539.5, "p95": 43495.5, "sample_count": 208},
        "gpu": {"p05": 3541.8, "p95": 29669.2, "sample_count": 96},
    },
}

_DEFAULT_CPU_REF = dict(NORMALIZATION_HISTORY[NORMALIZATION_VERSION]["cpu"])
_DEFAULT_GPU_REF = dict(NORMALIZATION_HISTORY[NORMALIZATION_VERSION]["gpu"])


@dataclass(frozen=True)
class WorkloadProfile:
    name: str
    cpu_weight: float
    gpu_weight: float
    description: str
    rationale: str


WORKLOAD_PROFILES: Dict[str, WorkloadProfile] = {
    "Gaming": WorkloadProfile(
        name="Gaming",
        cpu_weight=0.30,
        gpu_weight=0.70,
        description="Emphasizes 3D graphics rendering throughput (GPU) with supporting CPU frame-pacing capacity.",
        rationale=(
            "Engineering heuristic: modern 1080p/1440p/4K gaming workloads are primarily GPU-bound (0.70 weight), "
            "while single/multi-core CPU speed governs frame-time consistency and simulation overhead (0.30 weight)."
        ),
    ),
    "Productivity": WorkloadProfile(
        name="Productivity",
        cpu_weight=0.70,
        gpu_weight=0.30,
        description="Emphasizes multi-threaded CPU compute for compilation, encoding, and data workloads with GPU acceleration.",
        rationale=(
            "Engineering heuristic: compilation, multitasking, and CPU-heavy creative pipelines rely primarily on "
            "multi-core CPU throughput (0.70 weight), with secondary benefit from GPU hardware acceleration (0.30 weight)."
        ),
    ),
    "General Purpose": WorkloadProfile(
        name="General Purpose",
        cpu_weight=0.50,
        gpu_weight=0.50,
        description="Balanced CPU and GPU weighting for everyday computing, media, and mixed workloads.",
        rationale=(
            "Engineering heuristic: assigns equal importance (0.50 / 0.50) to CPU responsiveness and GPU display/media "
            "capability for general-purpose desktop use."
        ),
    ),
}


def validate_workload_profiles(profiles: Dict[str, WorkloadProfile]) -> None:
    """Validates that all workload profiles have non-negative weights summing to 1.0."""
    if not profiles:
        raise ValueError("WORKLOAD_PROFILES cannot be empty.")
    for key, prof in profiles.items():
        if prof.cpu_weight < 0.0 or prof.gpu_weight < 0.0:
            raise ValueError(f"Workload profile '{key}' has negative weights.")
        total = prof.cpu_weight + prof.gpu_weight
        if abs(total - 1.0) > 1e-9:
            raise ValueError(
                f"Workload profile '{key}' weights must sum to 1.0 (got {total:.6f})."
            )


# Validate module configuration at import time
validate_workload_profiles(WORKLOAD_PROFILES)


def resolve_workload_profile(usage_or_goal: Optional[str]) -> WorkloadProfile:
    """Maps a Build Mode usage or Upgrade Mode goal string to one of the 3 workload profiles."""
    text = str(usage_or_goal or "").strip().casefold()
    if any(k in text for k in ("gam", "fps", "gpu", "graphic")):
        return WORKLOAD_PROFILES["Gaming"]
    if any(
        k in text
        for k in (
            "product",
            "program",
            "code",
            "dev",
            "video",
            "edit",
            "render",
            "3d",
            "ml",
            "ai",
            "cpu",
            "processor",
            "workstation",
            "multitask",
        )
    ):
        return WORKLOAD_PROFILES["Productivity"]
    return WORKLOAD_PROFILES["General Purpose"]


def get_normalization_reference(
    category: str,
    version: Optional[str] = None,
) -> Optional[Dict[str, float]]:
    """
    Returns versioned p05/p95 reference bounds for 'cpu' or 'gpu' without silent
    unversioned drift across historical releases.
    """
    cat = str(category).strip().casefold()
    ver = version or NORMALIZATION_VERSION
    if ver in NORMALIZATION_HISTORY and cat in NORMALIZATION_HISTORY[ver]:
        return dict(NORMALIZATION_HISTORY[ver][cat])
    if ver == NORMALIZATION_VERSION:
        if cat == "cpu":
            return dict(_CPU_REF_BOUNDS)
        if cat == "gpu":
            return dict(_GPU_REF_BOUNDS)
    return None


def _load_reference_bounds() -> Tuple[Dict[str, float], Dict[str, float]]:
    """Returns version-anchored p05/p95 reference bounds matching NORMALIZATION_VERSION."""
    cpu_ref = dict(NORMALIZATION_HISTORY[NORMALIZATION_VERSION]["cpu"])
    gpu_ref = dict(NORMALIZATION_HISTORY[NORMALIZATION_VERSION]["gpu"])
    return cpu_ref, gpu_ref


_CPU_REF_BOUNDS, _GPU_REF_BOUNDS = _load_reference_bounds()


def normalize_benchmark_score(
    raw_score: Optional[float],
    category: str,
    version: Optional[str] = None,
) -> Optional[float]:
    """
    Normalizes a raw CPU (Cinebench R23) or GPU (Time Spy Graphics) score
    onto an independent 0–100 relative index using p05–p95 clipped scaling.

    Returns None when raw_score is None, non-finite, or non-positive.
    Never combines CPU and GPU raw scales.
    """
    if raw_score is None:
        return None
    try:
        val = float(raw_score)
    except (TypeError, ValueError):
        return None
    if not pd.notna(val) or val <= 0:
        return None

    ref = get_normalization_reference(category, version=version)
    if not ref:
        return None
    p05, p95 = ref["p05"], ref["p95"]

    span = p95 - p05
    if span <= 0:
        return None
    scaled = ((val - p05) / span) * 100.0
    clipped = max(0.0, min(100.0, scaled))
    return round(clipped, 1)


def _extract_valid_prediction(pred: Optional[Dict[str, Any]], category: str) -> Tuple[Optional[float], str, List[str]]:
    """
    Extracts a usable predicted score and reliability metadata from either:
    - PerformancePredictionService response (`status == 'available'`, `reliability_status`)
    - Enriched component mlPrediction dict (`status == 'success'`, `reliabilityStatus`)
    """
    if not pred or not isinstance(pred, dict):
        return None, "UNSUPPORTED", [f"{category.upper()} ML prediction is missing."]

    status = str(pred.get("status", "")).casefold()
    score = pred.get("score")
    rel = pred.get("reliability_status") or pred.get("reliabilityStatus") or "UNSUPPORTED"
    warnings = list(pred.get("coverage_warnings") or pred.get("coverageWarnings") or [])

    if status not in ("available", "success") or score is None:
        reason = pred.get("message") or pred.get("reason") or f"{category.upper()} prediction unavailable."
        if reason not in warnings:
            warnings.append(reason)
        return None, rel, warnings

    return float(score), str(rel), warnings


def compute_overall_workload_score(
    cpu_pred: Optional[Dict[str, Any]],
    gpu_pred: Optional[Dict[str, Any]],
    workload_name: Optional[str] = "General Purpose",
) -> Dict[str, Any]:
    """
    Computes the overall workload-aware performance score from independent
    CPU and GPU normalized indices (0–100 scale).

    Never adds raw Cinebench and Time Spy scores, never treats missing
    predictions as zero, and never fabricates an overall score when
    either CPU or GPU prediction is missing/unsupported.
    """
    profile = resolve_workload_profile(workload_name)

    cpu_raw, cpu_rel, cpu_warns = _extract_valid_prediction(cpu_pred, "cpu")
    gpu_raw, gpu_rel, gpu_warns = _extract_valid_prediction(gpu_pred, "gpu")

    cpu_index = normalize_benchmark_score(cpu_raw, "cpu")
    gpu_index = normalize_benchmark_score(gpu_raw, "gpu")

    all_warnings = cpu_warns + gpu_warns

    if cpu_index is None and gpu_index is None:
        return {
            "overall_performance_score": None,
            "cpu_performance_index": None,
            "gpu_performance_index": None,
            "cpu_predicted_score": None,
            "gpu_predicted_score": None,
            "cpu_weight": profile.cpu_weight,
            "gpu_weight": profile.gpu_weight,
            "workload_profile": profile.name,
            "workload_description": profile.description,
            "scoring_status": "unavailable",
            "reliability_summary": "UNSUPPORTED",
            "reliability_warnings": all_warnings,
            "score_explanation": "Overall workload score is unavailable because both CPU and GPU ML predictions are missing or unsupported.",
            "normalization_version": NORMALIZATION_VERSION,
            "is_relative_index": True,
        }

    if cpu_index is None or gpu_index is None:
        missing_part = "CPU" if cpu_index is None else "GPU"
        return {
            "overall_performance_score": None,
            "cpu_performance_index": cpu_index,
            "gpu_performance_index": gpu_index,
            "cpu_predicted_score": round(cpu_raw, 1) if cpu_raw is not None else None,
            "gpu_predicted_score": round(gpu_raw, 1) if gpu_raw is not None else None,
            "cpu_weight": profile.cpu_weight,
            "gpu_weight": profile.gpu_weight,
            "workload_profile": profile.name,
            "workload_description": profile.description,
            "scoring_status": "incomplete",
            "reliability_summary": "UNSUPPORTED" if (cpu_rel == "UNSUPPORTED" or gpu_rel == "UNSUPPORTED") else "LIMITED EVIDENCE",
            "reliability_warnings": all_warnings,
            "score_explanation": (
                f"Overall {profile.name} score is incomplete because the {missing_part} ML prediction is unavailable "
                "(missing predictions are never treated as zero)."
            ),
            "normalization_version": NORMALIZATION_VERSION,
            "is_relative_index": True,
        }

    overall = round(cpu_index * profile.cpu_weight + gpu_index * profile.gpu_weight, 1)

    # Determine most cautionary reliability status across CPU and GPU
    severity = {"SUPPORTED": 0, "LIMITED EVIDENCE": 1, "OUTSIDE TRAINING RANGE": 2, "UNSUPPORTED": 3}
    worst_rel = cpu_rel if severity.get(cpu_rel, 1) >= severity.get(gpu_rel, 1) else gpu_rel
    scoring_status = "complete" if worst_rel == "SUPPORTED" else "complete_with_warnings"

    explanation = (
        f"Relative {profile.name} index = {cpu_index:.1f} (CPU × {profile.cpu_weight:.2f}) + "
        f"{gpu_index:.1f} (GPU × {profile.gpu_weight:.2f}) = {overall:.1f}/100. "
        f"Derived from independent p05–p95 normalized ML benchmark estimates, not a measured FPS or full-system score."
    )

    return {
        "overall_performance_score": overall,
        "cpu_performance_index": cpu_index,
        "gpu_performance_index": gpu_index,
        "cpu_predicted_score": round(cpu_raw, 1) if cpu_raw is not None else None,
        "gpu_predicted_score": round(gpu_raw, 1) if gpu_raw is not None else None,
        "cpu_weight": profile.cpu_weight,
        "gpu_weight": profile.gpu_weight,
        "workload_profile": profile.name,
        "workload_description": profile.description,
        "scoring_status": scoring_status,
        "reliability_summary": worst_rel,
        "reliability_warnings": all_warnings,
        "score_explanation": explanation,
        "normalization_version": NORMALIZATION_VERSION,
        "is_relative_index": True,
    }


def compute_upgrade_workload_comparison(
    current_cpu_pred: Optional[Dict[str, Any]],
    current_gpu_pred: Optional[Dict[str, Any]],
    recommended_cpu_pred: Optional[Dict[str, Any]],
    recommended_gpu_pred: Optional[Dict[str, Any]],
    workload_name: Optional[str] = "General Purpose",
) -> Dict[str, Any]:
    """
    Computes before-vs-after workload scores for Upgrade Mode using the same
    workload profile weights and normalization version.
    """
    current = compute_overall_workload_score(current_cpu_pred, current_gpu_pred, workload_name)
    recommended = compute_overall_workload_score(recommended_cpu_pred, recommended_gpu_pred, workload_name)

    cur_overall = current.get("overall_performance_score")
    rec_overall = recommended.get("overall_performance_score")

    if cur_overall is not None and rec_overall is not None:
        abs_diff = round(rec_overall - cur_overall, 1)
        pct_diff = round((abs_diff / cur_overall) * 100.0, 1) if cur_overall > 0 else None
        status = "complete"
        if current.get("scoring_status") == "complete_with_warnings" or recommended.get("scoring_status") == "complete_with_warnings":
            status = "complete_with_warnings"
    else:
        abs_diff = None
        pct_diff = None
        status = "incomplete"

    return {
        "workload_profile": current["workload_profile"],
        "cpu_weight": current["cpu_weight"],
        "gpu_weight": current["gpu_weight"],
        "normalization_version": NORMALIZATION_VERSION,
        "comparison_status": status,
        "current": current,
        "recommended": recommended,
        "absolute_score_diff": abs_diff,
        "percentage_score_diff": pct_diff,
        "is_relative_index": True,
    }
