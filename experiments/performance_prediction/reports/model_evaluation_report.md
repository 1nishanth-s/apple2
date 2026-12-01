# BuildWise-AI — ML Model Evaluation, Reliability & Explainability Report

## 1. Project and Model Overview

BuildWise-AI uses two supervised scikit-learn regression pipelines to estimate empirical benchmark performance for CPUs and GPUs when direct benchmark measurements are unavailable or for side-by-side upgrade comparisons. Both production pipelines use regularized linear regression (Ridge Regression) paired with leakage-safe preprocessing (`SimpleImputer`, `StandardScaler`, `OneHotEncoder(handle_unknown="ignore")`).

- **CPU Model:** `buildwise_cpu_perf_regressor_v1` — Ridge Regression (\(\alpha = 25.0\)) predicting **Cinebench R23 Multi-Core Score (pts)**.
- **GPU Model:** `buildwise_gpu_perf_regressor_v1` — Ridge Regression (\(\alpha = 0.1\)) predicting **3DMark Time Spy Graphics Score (pts)**.

---

## 2. CPU Training Dataset Description

- **Source File:** `experiments/performance_prediction/data/cpu_training_dataset.csv`
- **Observations:** **208** CPUs with verified Cinebench R23 Multi-Core scores.
- **Validation Groups (`group_id`):** **11** platform/socket families (`amd_am4, amd_am5, amd_str4, amd_str5, amd_strx4, amd_swrx8, intel_lga1151, intel_lga1200, intel_lga1700, intel_lga1851, intel_lga2066`).
- **Missing Data:** `base_clock_ghz` has 30 missing entries; imputed using training-fold median inside `Pipeline`.

---

## 3. GPU Training Dataset Description

- **Source File:** `experiments/performance_prediction/data/gpu_training_dataset.csv`
- **Observations:** **96** GPUs with verified 3DMark Time Spy Graphics scores.
- **Validation Groups (`group_id`):** **38** physical silicon die families (`amd_polaris_p10, amd_polaris_p20, amd_polaris_p21, amd_polaris_p30, amd_rdna1_navi14, amd_rdna2_navi21, amd_rdna2_navi22, amd_rdna2_navi23, amd_rdna2_navi24, amd_rdna3_navi31, amd_rdna3_navi32, amd_rdna3_navi33, amd_rdna4_navi44, amd_rdna4_navi48, intel_acm_g10, intel_acm_g11, intel_bmg_g21, nvidia_ada_ad102, nvidia_ada_ad103, nvidia_ada_ad104, nvidia_ada_ad106, nvidia_ada_ad107, nvidia_ampere_ga102, nvidia_ampere_ga104, nvidia_ampere_ga106, nvidia_ampere_ga107, nvidia_blackwell_gb202, nvidia_blackwell_gb203, nvidia_blackwell_gb205, nvidia_blackwell_gb206, nvidia_blackwell_gb207, nvidia_maxwell_gm206, nvidia_pascal_gp104, nvidia_pascal_gp107, nvidia_turing_tu102, nvidia_turing_tu104, nvidia_turing_tu106, nvidia_turing_tu117`).
- **Coverage Note:** Covers NVIDIA (Blackwell, Ada Lovelace, Ampere, Turing, Pascal, Maxwell), AMD (RDNA 4, RDNA 3, RDNA 2, RDNA 1, Polaris), and Intel (Xe2-HPG, Xe-HPG), with sparse coverage (`< 5` samples) on legacy/single-die families (`Maxwell`, `RDNA 1`, `Pascal`, `Xe2-HPG`).

---

## 4. Input Features

- **CPU Numeric (5 + 6 engineered interactions):** `cores`, `threads`, `boost_clock_ghz`, `base_clock_ghz`, `tdp_w`
- **CPU Categorical (3):** `brand`, `socket`, `ram_type`
- **GPU Numeric (6):** `vram_gb`, `memory_bus_width_bits`, `memory_bandwidth_gbps`, `base_clock_mhz`, `boost_clock_mhz`, `board_power_w`
- **GPU Categorical (3):** `architecture`, `chipmaker`, `memory_type`

---

## 5. Prediction Targets

- **CPU Target:** `cinebench_r23_multi_core_score` (Cinebench R23 Multi-Core Score, in `pts`, range 1,380 – 115,279 pts).
- **GPU Target:** `timespy_graphics_score` (3DMark Time Spy Graphics Score, in `pts`, range 1,851 – 47,760 pts).

---

## 6. Model Algorithms and Hyperparameters

- **CPU Pipeline:** `build_cpu_engineered_preprocessing_pipeline` (physical interactions + median impute + `StandardScaler` + `OneHotEncoder`) -> `Ridge(alpha=25.0, random_state=42)`.
- **GPU Pipeline:** Same leakage-safe `ColumnTransformer` -> `Ridge(alpha=0.1, random_state=42)`.

---

## 7. Train/Validation Split Methodology

- **Cross-Validation:** `GroupKFold` (`n_splits=5` for CPU, `n_splits=5` for GPU) on `group_id`.
- **Holdout Evaluation:** `GroupShuffleSplit` (`test_size=0.20`, `random_state=42`) on `group_id`.

---

## 8. Group Leakage Prevention

- All preprocessing transformers (`SimpleImputer`, `StandardScaler`, `OneHotEncoder`) are fitted **exclusively inside each training fold** and never on the full dataset.
- Every CV fold and holdout split is programmatically verified via `verify_no_group_leakage` (`train_groups.isdisjoint(val_groups)`), guaranteeing that no CPU socket platform or GPU silicon die leaks across train and validation partitions.

---

## 9. Cross-Validation Results

| Model | CV Folds | CV R² (Mean ± Std) | CV MAE (Mean ± Std) | CV RMSE (Mean ± Std) | OOF R² | OOF MAE |
|---|---:|---:|---:|---:|---:|---:|
| CPU Ridge (alpha=25.0) | 5 | 0.9213 ± 0.0507 | 2,871.0 ± 1,794.0 | 3,996.8 ± 2,571.3 | 0.9280 | 2,780.9 |
| GPU Ridge (alpha=0.1) | 5 | 0.8893 ± 0.0653 | 1,858.1 ± 563.2 | 2,243.5 ± 710.5 | 0.9260 | 1,848.0 |

---

## 10. Holdout Metrics

| Model | Train / Test Samples | Held-Out Groups | Holdout MAE | Holdout RMSE | Holdout R² |
|---|---:|---|---:|---:|---:|
| CPU Ridge (alpha=25.0) | 143 / 65 | `amd_am4, amd_swrx8, intel_lga1851` | 1,366.7 | 2,324.5 | 0.9710 |
| GPU Ridge (alpha=0.1) | 83 / 13 | `amd_rdna1_navi14, amd_rdna2_navi22, amd_rdna4_navi48, nvidia_blackwell_gb202, nvidia_blackwell_gb203, nvidia_blackwell_gb207, nvidia_pascal_gp107, nvidia_turing_tu106` | 2,072.3 | 2,412.8 | 0.9628 |

**GPU Holdout Note:** On the deterministic `GroupShuffleSplit(random_state=42)` holdout across 13 held-out GPUs (`amd_rdna1_navi14, amd_rdna2_navi22, amd_rdna4_navi48, nvidia_blackwell_gb202, nvidia_blackwell_gb203, nvidia_blackwell_gb207, nvidia_pascal_gp107, nvidia_turing_tu106`, target std **12,504.6 pts** vs full dataset std **8,616.8 pts**), GPU Ridge achieves Holdout R² = **0.9628** and Holdout MAE = **2,072.3 pts** (vs DummyRegressor MAE = 10,410.9 pts).

---

## 11. Baseline Comparisons (DummyRegressor Mean)

| Model | Ridge CV MAE | Dummy CV MAE | Ridge Holdout MAE | Dummy Holdout MAE | Ridge CV R² | Dummy CV R² |
|---|---:|---:|---:|---:|---:|---:|
| CPU | 2,871.0 | 13,045.8 | 1,366.7 | 12,132.7 | 0.9213 | -0.9652 |
| GPU | 1,858.1 | 7,145.4 | 2,072.3 | 10,410.9 | 0.8893 | -0.4032 |

---

## 12. Actual vs Predicted Plots

Generated from out-of-fold GroupKFold validation predictions in `experiments/performance_prediction/reports/`:
- `cpu_actual_vs_predicted.svg`
- `gpu_actual_vs_predicted.svg`

---

## 13. Residual Analysis

Generated from out-of-fold GroupKFold validation residuals (`actual - predicted`):
- `cpu_residuals.svg` & `cpu_error_distribution.svg` — CPU OOF MAE: **2,780.9 pts**, 80th percentile abs error: **4,589.9 pts**.
- `gpu_residuals.svg` & `gpu_error_distribution.svg` — GPU OOF MAE: **1,848.0 pts**, 80th percentile abs error: **2,599.5 pts**.

---

## 14. Feature Importance Results

### CPU Feature Importance (Grouped OOF Permutation + Ridge Coefficients)

| feature | feature_type | encoded_levels | oof_perm_r2_drop_mean | oof_perm_r2_drop_std | oof_perm_mae_increase | ridge_coef_signed | ridge_coef_magnitude |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cores | numeric | 1 | 0.5663 | 0.0927 | 5,410.0 | 2,155.0 | 2,155.0 |
| threads | numeric | 1 | 0.1477 | 0.0928 | 1,807.0 | 2,185.1 | 2,185.1 |
| boost_clock_ghz | numeric | 1 | 0.0644 | 0.0451 | 1,053.7 | 1,812.7 | 1,812.7 |
| tdp_w | numeric | 1 | 0.0250 | 0.0126 | 489.6 | 2,431.6 | 2,431.6 |
| ram_type | categorical (grouped) | 3 | 0.0082 | 0.0164 | 356.8 | nan | 1,030.8 |
| brand | categorical (grouped) | 2 | 0.0009 | 0.0021 | 33.1 | nan | 1,167.3 |
| base_clock_ghz | numeric | 1 | 0.0001 | 0.0016 | -7.5000 | 68.9 | 68.9 |
| socket | categorical (grouped) | 11 | 0.0000 | 0.0000 | 0.0000 | nan | 2,418.2 |

### GPU Feature Importance (Grouped OOF Permutation + Ridge Coefficients)

| feature | feature_type | encoded_levels | oof_perm_r2_drop_mean | oof_perm_r2_drop_std | oof_perm_mae_increase | ridge_coef_signed | ridge_coef_magnitude |
| --- | --- | --- | --- | --- | --- | --- | --- |
| memory_bandwidth_gbps | numeric | 1 | 0.5056 | 0.3854 | 2,565.3 | 4,217.3 | 4,217.3 |
| board_power_w | numeric | 1 | 0.5015 | 0.2185 | 2,231.8 | 4,344.3 | 4,344.3 |
| architecture | categorical (grouped) | 13 | 0.2743 | 0.0722 | 1,722.5 | nan | 14,096.2 |
| memory_bus_width_bits | numeric | 1 | 0.1233 | 0.0518 | 831.3 | -1,892.5 | 1,892.5 |
| boost_clock_mhz | numeric | 1 | 0.0459 | 0.0778 | 290.4 | -1,402.2 | 1,402.2 |
| chipmaker | categorical (grouped) | 3 | 0.0266 | 0.0274 | 179.2 | nan | 1,245.0 |
| vram_gb | numeric | 1 | 0.0204 | 0.0190 | 134.8 | 692.3 | 692.3 |
| base_clock_mhz | numeric | 1 | 0.0114 | 0.0147 | 115.1 | 18.5 | 18.5 |
| memory_type | categorical (grouped) | 4 | 0.0086 | 0.0393 | -27.1 | nan | 1,027.1 |

**Interpretation Caveats:**
- Feature importance reflects statistical association within the available training dataset, **not** physical causation.
- Hardware specifications are strongly collinear (e.g., CPU `cores` and `threads`; GPU `memory_bus_width_bits`, `memory_bandwidth_gbps`, and `vram_gb`). Permuting one correlated feature can underestimate shared variance or shift weight between correlated columns.

---

## 15. Prediction Reliability Methodology

At inference time, `experiments/performance_prediction/reliability.py` classifies each prediction into one of four categories using observed training distributions (no fabricated confidence probabilities):
1. **SUPPORTED:** All required features present, numeric specs within `[p05, p95]` (or well inside observed `[min, max]`), and categorical values observed with at least 5 training samples.
2. **LIMITED EVIDENCE:** Specs are within `[min, max]` and categories are known, but optional fields were median-imputed, values lie in the `[min, p05)` or `(p95, max]` tail, or a category has `< 5` training observations (e.g. Intel Xe2-HPG GPUs or HEDT CPU sockets).
3. **OUTSIDE TRAINING RANGE:** Numeric values fall outside observed `[min, max]` bounds, categorical values were unseen during training, or linear extrapolation hits a non-positive boundary.
4. **UNSUPPORTED:** Required features are missing/invalid, model artifact is unavailable, or component category is not CPU/GPU.

---

## 16. Limitations

1. **Linear Extrapolation:** Ridge regression assumes additive linear scaling in feature space; extreme core counts or unseen architectures can extrapolate inaccurately.
2. **GPU Sample Size & Sparse Dies:** 96 GPU observations across 38 silicon dies; single-die architectures (`Maxwell`, `RDNA 1`, `Pascal`, `Xe2-HPG`) still carry elevated cross-architecture uncertainty (`LIMITED EVIDENCE`).
3. **Unmodeled Hardware Factors:** Cache sizes (e.g. AMD 3D V-Cache), shader/CUDA core counts, and power-limit throttling are not explicit features in the current schema.

---

## 17. Model Version Information

- **CPU Model:** `buildwise_cpu_perf_regressor_v1` | Artifact SHA-256: `90620358a674e221...` | Trained: `2026-11-28T07:06:40.229085+00:00`
- **GPU Model:** `buildwise_gpu_perf_regressor_v1` | Artifact SHA-256: `5c8828081f8b6c12...` | Trained: `2026-11-28T06:25:05.222859+00:00`
