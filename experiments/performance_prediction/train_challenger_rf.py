"""
BuildMate — Experimental Challenger Model Training (RandomForestRegressor)

Trains CPU and GPU Random Forest Regressor challenger pipelines using the exact
same training datasets, feature engineering, and GroupKFold / GroupShuffleSplit
validation splits as the production Ridge Regression models.

Strictly preserves all production Ridge Regression artifacts and metadata.
"""
from __future__ import annotations

import hashlib
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from experiments.performance_prediction import config
from experiments.performance_prediction.cpu_features import (
    CPU_ENGINEERED_NUMERIC_FEATURES,
    add_cpu_engineered_columns,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("train_challenger_rf")

MODELS_DIR = config.CURRENT_DIR / "models"
DATA_DIR = config.CURRENT_DIR / "data"


def get_file_sha256(filepath: Path) -> str:
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def build_rf_pipeline(
    numeric_features: List[str],
    categorical_features: List[str],
    is_cpu: bool,
    rf_params: Dict[str, Any],
) -> Pipeline:
    num_pipe = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    cat_pipe = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="constant", fill_value="Unknown")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", num_pipe, numeric_features),
            ("cat", cat_pipe, categorical_features),
        ]
    )
    steps: List[Any] = []
    if is_cpu:
        steps.append(("feature_engineering", FunctionTransformer(add_cpu_engineered_columns)))
    steps.append(("preprocessor", preprocessor))
    steps.append(("regressor", RandomForestRegressor(**rf_params)))
    return Pipeline(steps)


def train_and_evaluate_rf(
    device_type: str,
    dataset_path: Path,
    target_col: str,
    benchmark_label: str,
    numeric_features: List[str],
    categorical_features: List[str],
    raw_feature_list: List[str],
    artifact_filename: str,
    metadata_filename: str,
    is_cpu: bool,
) -> Dict[str, Any]:
    df = pd.read_csv(dataset_path)
    X = df[raw_feature_list].copy()
    y = df[target_col].astype(float).values
    groups = df["group_id"].astype(str).values

    rf_params = {
        "n_estimators": 200,
        "max_depth": 12,
        "min_samples_leaf": 2,
        "random_state": 42,
        "n_jobs": -1,
    }

    # 1. 5-Fold GroupKFold Cross-Validation
    gkf = GroupKFold(n_splits=5)
    cv_maes, cv_rmses, cv_r2s = [], [], []
    for train_idx, val_idx in gkf.split(X, y, groups):
        pipe = build_rf_pipeline(numeric_features, categorical_features, is_cpu, rf_params)
        pipe.fit(X.iloc[train_idx], y[train_idx])
        preds = pipe.predict(X.iloc[val_idx])
        cv_maes.append(float(mean_absolute_error(y[val_idx], preds)))
        cv_rmses.append(float(root_mean_squared_error(y[val_idx], preds)))
        cv_r2s.append(float(r2_score(y[val_idx], preds)))

    # 2. GroupShuffleSplit Holdout Evaluation (identical seed=42, test_size=0.2)
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_idx, test_idx = next(gss.split(X, y, groups))
    holdout_pipe = build_rf_pipeline(numeric_features, categorical_features, is_cpu, rf_params)
    holdout_pipe.fit(X.iloc[train_idx], y[train_idx])
    holdout_preds = holdout_pipe.predict(X.iloc[test_idx])

    holdout_metrics = {
        "train_samples": int(len(train_idx)),
        "test_samples": int(len(test_idx)),
        "test_groups": sorted(list(set(groups[test_idx]))),
        "mae": float(mean_absolute_error(y[test_idx], holdout_preds)),
        "rmse": float(root_mean_squared_error(y[test_idx], holdout_preds)),
        "r2": float(r2_score(y[test_idx], holdout_preds)),
    }

    # 3. Fit final challenger pipeline on full dataset
    final_pipe = build_rf_pipeline(numeric_features, categorical_features, is_cpu, rf_params)
    final_pipe.fit(X, y)

    artifact_path = MODELS_DIR / artifact_filename
    joblib.dump(final_pipe, artifact_path)

    metadata: Dict[str, Any] = {
        "model_id": f"buildmate_{device_type.lower()}_rf_challenger_v1",
        "status": "experimental",
        "is_active_production": False,
        "device_type": device_type,
        "task": f"{device_type} Empirical Benchmark Regression (Experimental Challenger)",
        "target_variable": target_col,
        "benchmark_target": benchmark_label,
        "selected_algorithm": "RandomForestRegressor (n_estimators=200, max_depth=12)",
        "hyperparameters": rf_params,
        "features": {
            "numeric_features": numeric_features,
            "categorical_features": categorical_features,
            "feature_list": raw_feature_list,
            "total_features": len(raw_feature_list),
        },
        "dataset": {
            "source_file": dataset_path.name,
            "sample_count": int(len(df)),
            "group_column": "group_id",
            "group_count": int(pd.Series(groups).nunique()),
            "groups": sorted(list(set(groups))),
            "sha256": get_file_sha256(dataset_path),
        },
        "validation_strategy": {
            "cross_validation": "GroupKFold",
            "cv_splits": 5,
            "holdout_method": "GroupShuffleSplit",
            "holdout_test_size": 0.2,
            "holdout_random_state": 42,
        },
        "metrics": {
            "cv": {
                "mae_mean": float(np.mean(cv_maes)),
                "mae_std": float(np.std(cv_maes)),
                "rmse_mean": float(np.mean(cv_rmses)),
                "rmse_std": float(np.std(cv_rmses)),
                "r2_mean": float(np.mean(cv_r2s)),
                "r2_std": float(np.std(cv_r2s)),
            },
            "holdout": holdout_metrics,
        },
        "artifacts": {
            "pipeline_file": artifact_filename,
            "pipeline_sha256": get_file_sha256(artifact_path),
        },
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "library_versions": {
            "scikit_learn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "joblib": joblib.__version__,
        },
    }

    metadata_path = MODELS_DIR / metadata_filename
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    logger.info(
        "%s RF Challenger trained | CV R2=%.3f, MAE=%.1f, RMSE=%.1f | Holdout R2=%.3f, MAE=%.1f",
        device_type,
        metadata["metrics"]["cv"]["r2_mean"],
        metadata["metrics"]["cv"]["mae_mean"],
        metadata["metrics"]["cv"]["rmse_mean"],
        holdout_metrics["r2"],
        holdout_metrics["mae"],
    )
    return metadata


def main() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    cpu_raw_numeric = ["cores", "threads", "boost_clock_ghz", "base_clock_ghz", "tdp_w"]
    cpu_cat = ["brand", "socket", "ram_type"]
    cpu_all_numeric = cpu_raw_numeric + list(CPU_ENGINEERED_NUMERIC_FEATURES)

    train_and_evaluate_rf(
        device_type="CPU",
        dataset_path=DATA_DIR / "cpu_training_dataset.csv",
        target_col="cinebench_r23_multi_core_score",
        benchmark_label="Cinebench R23 Multi-Core",
        numeric_features=cpu_all_numeric,
        categorical_features=cpu_cat,
        raw_feature_list=cpu_raw_numeric + cpu_cat,
        artifact_filename="challenger_cpu_rf_pipeline.joblib",
        metadata_filename="cpu_rf_model_metadata.json",
        is_cpu=True,
    )

    gpu_numeric = [
        "vram_gb",
        "memory_bus_width_bits",
        "memory_bandwidth_gbps",
        "base_clock_mhz",
        "boost_clock_mhz",
        "board_power_w",
    ]
    gpu_cat = ["architecture", "chipmaker", "memory_type"]

    train_and_evaluate_rf(
        device_type="GPU",
        dataset_path=DATA_DIR / "gpu_training_dataset.csv",
        target_col="timespy_graphics_score",
        benchmark_label="3DMark Time Spy Graphics",
        numeric_features=gpu_numeric,
        categorical_features=gpu_cat,
        raw_feature_list=gpu_numeric + gpu_cat,
        artifact_filename="challenger_gpu_rf_pipeline.joblib",
        metadata_filename="gpu_rf_model_metadata.json",
        is_cpu=False,
    )


if __name__ == "__main__":
    main()
