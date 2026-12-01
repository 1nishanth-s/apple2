"""
BuildWise-AI — Phase 29: Canonical GPU Specification Consolidation Script

Merges the 1:1 GPU datasets:
  - data/ml/gpu_feature_enrichment_v1.csv (long EAV feature observations)
  - data/ml/gpu_family_groups_v1.csv (wide silicon die & architecture groupings)
into one canonical, provenance-complete dataset:
  - data/ml/gpu_specifications_v1.csv (1 row per enriched GPU)

Usage:
    .\\.venv\\Scripts\\python.exe scripts\\ml\\consolidate_gpu_specs.py
"""
from __future__ import annotations

from pathlib import Path
import sys
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_ML = REPO_ROOT / "data" / "ml"
ARCHIVE_ML = REPO_ROOT / "archive" / "legacy_datasets"
OUTPUT_CSV = DATA_ML / "gpu_specifications_v1.csv"

CANONICAL_COLUMNS = [
    "component_id",
    "brand",
    "exact_marketing_model",
    "architecture",
    "chipmaker",
    "gpu_codename",
    "silicon_die",
    "base_die_group_id",
    "sku_group_id",
    "vram_gb",
    "memory_type",
    "memory_bus_width_bits",
    "memory_bandwidth_gbps",
    "memory_speed_gbps",
    "base_clock_mhz",
    "boost_clock_mhz",
    "game_clock_mhz",
    "board_power_w",
    "tgp_w",
    "power_definition",
    "cuda_cores",
    "stream_processors",
    "compute_units",
    "sm_count",
    "xe_cores",
    "xmx_engines",
    "rt_cores",
    "ray_accelerators",
    "ray_tracing_units",
    "tensor_cores",
    "ai_accelerators",
    "cache_l2_mb",
    "infinity_cache_mb",
    "rdna_generation",
    "source_name",
    "source_url",
    "verification_date",
    "verification_status",
    "grouping_rationale",
    "notes",
]


def _resolve_source(filename: str) -> Path:
    for base in (DATA_ML, ARCHIVE_ML):
        candidate = base / filename
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"Could not find {filename} in {DATA_ML} or {ARCHIVE_ML}")


def consolidate_gpu_specifications(output_path: Path = OUTPUT_CSV) -> pd.DataFrame:
    enrich_path = _resolve_source("gpu_feature_enrichment_v1.csv")
    family_path = _resolve_source("gpu_family_groups_v1.csv")

    enrich_df = pd.read_csv(enrich_path)
    family_df = pd.read_csv(family_path)

    if enrich_df.duplicated(subset=["component_id", "feature_name"]).any():
        raise ValueError("Duplicate (component_id, feature_name) detected in gpu_feature_enrichment_v1.csv")
    if family_df.duplicated(subset=["component_id"]).any():
        raise ValueError("Duplicate component_id detected in gpu_family_groups_v1.csv")

    enrich_df["canonical_val"] = enrich_df["verified_value"].combine_first(enrich_df["value"])
    pivot = enrich_df.pivot(index="component_id", columns="feature_name", values="canonical_val")

    # Preserve per-GPU provenance metadata (1 distinct source_url per GPU)
    prov_rows = []
    for cid, grp in enrich_df.groupby("component_id", sort=False):
        first = grp.iloc[0]
        notes = [str(n).strip() for n in grp["notes"].dropna().unique() if str(n).strip()]
        prov_rows.append({
            "component_id": str(cid).strip(),
            "source_name": str(first.get("source_name", "")).strip(),
            "source_url": str(first.get("source_url", "")).strip(),
            "verification_date": str(first.get("verification_date", "")).strip(),
            "verification_status": str(first.get("verification_status", "")).strip(),
            "notes": "; ".join(notes),
            "enrichment_model": str(first.get("model", "")).strip(),
        })
    prov_df = pd.DataFrame(prov_rows).set_index("component_id")

    fam_by_cid = family_df.set_index("component_id")
    all_cids = sorted(set(pivot.index.astype(str)) | set(fam_by_cid.index.astype(str)))

    records = []
    for cid in all_cids:
        enr = pivot.loc[cid].dropna().to_dict() if cid in pivot.index else {}
        fam = fam_by_cid.loc[cid].dropna().to_dict() if cid in fam_by_cid.index else {}
        prv = prov_df.loc[cid].to_dict() if cid in prov_df.index else {}

        rec = {
            "component_id": cid,
            "brand": fam.get("brand") or enr.get("brand", ""),
            "exact_marketing_model": fam.get("exact_marketing_model") or prv.get("enrichment_model", ""),
            "architecture": enr.get("architecture") or fam.get("architecture", ""),
            "chipmaker": enr.get("chipmaker") or fam.get("brand", ""),
            "gpu_codename": enr.get("gpu_codename") or fam.get("gpu_codename", ""),
            "silicon_die": fam.get("silicon_die") or enr.get("die", ""),
            "base_die_group_id": fam.get("base_die_group_id", ""),
            "sku_group_id": fam.get("sku_group_id", ""),
            "source_name": prv.get("source_name", ""),
            "source_url": prv.get("source_url") or fam.get("supporting_source_url") or fam.get("evidence_url", ""),
            "verification_date": prv.get("verification_date", ""),
            "verification_status": prv.get("verification_status") or fam.get("verification_status", ""),
            "grouping_rationale": fam.get("grouping_rationale", ""),
            "notes": prv.get("notes", ""),
        }
        for col in CANONICAL_COLUMNS:
            if col not in rec:
                rec[col] = enr.get(col, "")
        records.append(rec)

    out_df = pd.DataFrame(records)[CANONICAL_COLUMNS]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(output_path, index=False)
    return out_df


if __name__ == "__main__":
    df = consolidate_gpu_specifications()
    print(f"Generated {OUTPUT_CSV} with {len(df)} unique GPUs and {len(df.columns)} columns.")
    sys.exit(0)
