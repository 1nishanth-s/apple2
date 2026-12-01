"""
BuildWise-AI — Phase 31: Final Production Catalog Filtering

Creates a pre-filter backup under archive/backups/pre_phase31_catalog_20261129/,
identifies eligible production components dynamically (non-DISCONTINUED lifecycle
and >= 1 valid positive INR price observation), archives the 136 excluded records
and their historical price/benchmark/market-status rows under archive/catalog_excluded/,
and writes filtered operational datasets under data/.
"""
from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.recommender.catalog_data import build_prices_lookup

DATA_DIR = REPO_ROOT / "data"
ARCHIVE_DIR = REPO_ROOT / "archive" / "catalog_excluded"
BACKUP_DIR = REPO_ROOT / "archive" / "backups" / "pre_phase31_catalog_20261129"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    source_files = [
        "components.csv",
        "prices.csv",
        "benchmarks.csv",
        "component_market_status.csv",
    ]
    for fname in source_files:
        src = DATA_DIR / fname
        dst = BACKUP_DIR / fname
        if not dst.exists():
            shutil.copy2(src, dst)

    comp_df = pd.read_csv(BACKUP_DIR / "components.csv")
    prices_df = pd.read_csv(BACKUP_DIR / "prices.csv")
    bench_df = pd.read_csv(BACKUP_DIR / "benchmarks.csv")
    mkt_df = pd.read_csv(BACKUP_DIR / "component_market_status.csv")

    prices_lookup = build_prices_lookup(prices_df)
    priced_ids = {cid for cid, entries in prices_lookup.items() if entries}
    discontinued_ids = set(
        mkt_df[mkt_df["lifecycle_status"].astype(str).str.strip() == "DISCONTINUED"]["component_id"]
        .astype(str)
        .str.strip()
    )

    comp_ids_series = comp_df["component_id"].astype(str).str.strip()
    all_ids = set(comp_ids_series)
    unpriced_ids = all_ids - priced_ids
    excluded_ids = discontinued_ids | unpriced_ids
    production_ids = all_ids - excluded_ids

    # Production filtered frames (preserving original row ordering)
    prod_comp = comp_df[comp_ids_series.isin(production_ids)].copy()
    excl_comp = comp_df[comp_ids_series.isin(excluded_ids)].copy()

    prod_prices = prices_df[prices_df["component_id"].astype(str).str.strip().isin(production_ids)].copy()
    excl_prices = prices_df[prices_df["component_id"].astype(str).str.strip().isin(excluded_ids)].copy()

    prod_bench = bench_df[bench_df["component_id"].astype(str).str.strip().isin(production_ids)].copy()
    excl_bench = bench_df[bench_df["component_id"].astype(str).str.strip().isin(excluded_ids)].copy()

    prod_mkt = mkt_df[mkt_df["component_id"].astype(str).str.strip().isin(production_ids)].copy()
    excl_mkt = mkt_df[mkt_df["component_id"].astype(str).str.strip().isin(excluded_ids)].copy()

    # Integrity assertions before writing
    assert len(prod_comp) + len(excl_comp) == len(comp_df)
    assert len(prod_prices) + len(excl_prices) == len(prices_df)
    assert len(prod_bench) + len(excl_bench) == len(bench_df)
    assert len(prod_mkt) + len(excl_mkt) == len(mkt_df)
    assert set(prod_comp["component_id"].astype(str)) == set(
        prod_prices["component_id"].astype(str).str.strip()
    ), "Every production component must have >= 1 valid price row"
    assert (prod_mkt["lifecycle_status"] != "DISCONTINUED").all()

    # Write archives first
    excl_comp.to_csv(ARCHIVE_DIR / "components_excluded.csv", index=False)
    excl_prices.to_csv(ARCHIVE_DIR / "prices_excluded.csv", index=False)
    excl_bench.to_csv(ARCHIVE_DIR / "benchmarks_excluded.csv", index=False)
    excl_mkt.to_csv(ARCHIVE_DIR / "component_market_status_excluded.csv", index=False)

    # Preserve original catalog ordering metadata for deterministic ML dataset reconstruction
    import json
    (ARCHIVE_DIR / "historical_component_order.json").write_text(
        json.dumps(comp_ids_series.tolist(), indent=2),
        encoding="utf-8",
    )

    # Write filtered operational production datasets
    prod_comp.to_csv(DATA_DIR / "components.csv", index=False)
    prod_prices.to_csv(DATA_DIR / "prices.csv", index=False)
    prod_bench.to_csv(DATA_DIR / "benchmarks.csv", index=False)
    prod_mkt.to_csv(DATA_DIR / "component_market_status.csv", index=False)

    print(f"Original components: {len(comp_df)}")
    print(f"Discontinued: {len(discontinued_ids)}")
    print(f"Non-discontinued unpriced: {len(unpriced_ids - discontinued_ids)}")
    print(f"Excluded archived: {len(excl_comp)}")
    print(f"Production components: {len(prod_comp)} (unique: {prod_comp['component_id'].nunique()})")
    print(f"Production prices: {len(prod_prices)} (archived: {len(excl_prices)})")
    print(f"Production benchmarks: {len(prod_bench)} (archived: {len(excl_bench)})")
    print(f"Production market_status: {len(prod_mkt)} (archived: {len(excl_mkt)})")
    for fname in source_files:
        print(f"SHA256 data/{fname}: {_sha256(DATA_DIR / fname)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
