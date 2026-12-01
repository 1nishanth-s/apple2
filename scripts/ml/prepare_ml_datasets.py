"""
BuildWise-AI — Reusable Supervised ML Dataset Preparation & Checksum Verification

Regenerates canonical CPU and GPU regression training datasets under
experiments/performance_prediction/data/ and verifies SHA-256 parity against
model metadata.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.performance_prediction.config import (
    CPU_TRAINING_CSV,
    GPU_TRAINING_CSV,
)
from experiments.performance_prediction.dataset_preparation import prepare_all_datasets


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    df_cpu, df_gpu = prepare_all_datasets()
    models_dir = REPO_ROOT / "experiments" / "performance_prediction" / "models"
    cpu_meta = json.loads((models_dir / "cpu_model_metadata.json").read_text(encoding="utf-8"))
    gpu_meta = json.loads((models_dir / "gpu_model_metadata.json").read_text(encoding="utf-8"))

    cpu_sha = _sha256(CPU_TRAINING_CSV)
    gpu_sha = _sha256(GPU_TRAINING_CSV)
    cpu_match = cpu_sha == cpu_meta["dataset"]["sha256"]
    gpu_match = gpu_sha == gpu_meta["dataset"]["sha256"]

    print(f"CPU training rows: {len(df_cpu)} | SHA-256 match: {cpu_match} ({cpu_sha[:12]})")
    print(f"GPU training rows: {len(df_gpu)} | SHA-256 match: {gpu_match} ({gpu_sha[:12]})")
    return 0 if (cpu_match and gpu_match) else 1


if __name__ == "__main__":
    raise SystemExit(main())
