"""
BuildWise-AI — Phase 21: Controlled Price Import & Audit

Validates `phase21_staged_prices.csv` against `data/components.csv` and existing
`data/prices.csv` (duplicate detection, schema, URL, date, availability, INR checks),
appends only approved non-duplicate rows to `data/prices.csv`, and prints SHA-256
and coverage metrics.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

from experiments.price_research.phase20_price_audit import run_price_coverage_audit
from src.validator import validate_prices

COMPONENTS_CSV = PROJECT_ROOT / "data" / "components.csv"
PRICES_CSV = PROJECT_ROOT / "data" / "prices.csv"
STAGED_CSV = Path(__file__).resolve().parent / "phase21_staged_prices.csv"


def get_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def run_controlled_import(dry_run: bool = False) -> Dict[str, Any]:
    comp_df = pd.read_csv(COMPONENTS_CSV)
    existing_prices = pd.read_csv(PRICES_CSV)
    staged_df = pd.read_csv(STAGED_CSV)

    archive_dir = COMPONENTS_CSV.parent.parent / "archive" / "catalog_excluded"
    arch_comp_path = archive_dir / "components_excluded.csv"
    arch_prices_path = archive_dir / "prices_excluded.csv"
    ref_comp_df = (
        pd.concat([comp_df, pd.read_csv(arch_comp_path)], ignore_index=True)
        if arch_comp_path.is_file()
        else comp_df
    )
    ref_prices_df = (
        pd.concat([existing_prices, pd.read_csv(arch_prices_path)], ignore_index=True)
        if arch_prices_path.is_file()
        else existing_prices
    )

    # Validate schema & values against operational + archived historical catalog
    issues = validate_prices(staged_df, ref_comp_df)
    if issues:
        raise ValueError(f"Staged prices failed validation: {issues}")

    # Check duplicates against existing operational + archived prices (by price_id or component+seller+checked_at)
    existing_pids = set(ref_prices_df["price_id"].astype(str))
    existing_keys = set(
        zip(
            ref_prices_df["component_id"].astype(str),
            ref_prices_df["seller"].astype(str),
            ref_prices_df["checked_at"].astype(str),
        )
    )

    to_append = []
    skipped = []
    for _, row in staged_df.iterrows():
        pid = str(row["price_id"])
        key = (str(row["component_id"]), str(row["seller"]), str(row["checked_at"]))
        if pid in existing_pids or key in existing_keys:
            skipped.append(pid)
        else:
            to_append.append(row.to_dict())

    if to_append and not dry_run:
        append_df = pd.DataFrame(to_append)
        combined = pd.concat([existing_prices, append_df], ignore_index=True)
        combined.to_csv(PRICES_CSV, index=False)

    new_hash = get_sha256(PRICES_CSV)
    audit = run_price_coverage_audit()
    return {
        "imported_count": len(to_append),
        "skipped_duplicates": skipped,
        "prices_sha256": new_hash,
        "audit": audit,
    }


if __name__ == "__main__":
    res = run_controlled_import(dry_run=False)
    print(f"Imported: {res['imported_count']} | Skipped: {res['skipped_duplicates']}")
    print(f"New prices.csv SHA-256: {res['prices_sha256']}")
    a = res["audit"]
    print(
        f"Final: {a['total_components']} components, {a['total_price_observations']} obs, "
        f"{a['unique_priced_components']} unique priced ({a['unique_coverage_pct']}%), "
        f"{a['unique_unpriced_components']} unpriced"
    )
