# BuildWise-AI — ML Model Evaluation, Reliability & Explainability Report

## 1. Project and Model Overview

BuildWise-AI uses two supervised scikit-learn regression pipelines to estimate empirical benchmark performance for CPUs and GPUs when direct benchmark measurements are unavailable or for side-by-side upgrade comparisons. Both production pipelines use regularized linear regression (Ridge Regression) paired with leakage-safe preprocessing (`SimpleImputer`, `StandardScaler`, `OneHotEncoder(handle_unknown="ignore")`).

- **CPU Model:** `buildwise_cpu_perf_regressor_v1` — Ridge Regression (\(\alpha = 25.0\)) predicting **Cinebench R23 Multi-Core Score (pts)**.
- **GPU Model:** `buildwise_gpu_perf_regressor_v1` — Ridge Regression (\(\alpha = 1.0\)) predicting **3DMark Time Spy Graphics Score (pts)**.

---

## 2. CPU Training Dataset Description

- **Source File:** `experiments/performance_prediction/data/cpu_training_dataset.csv`
- **Observations:** **208** CPUs with verified Cinebench R23 Multi-Core scores.
- **Validation Groups (`group_id`):** **11** platform/socket families (`amd_am4, amd_am5, amd_str4, amd_str5, amd_strx4, amd_swrx8, intel_lga1151, intel_lga1200, intel_lga1700, intel_lga1851, intel_lga2066`).
- **Missing Data:** `base_clock_ghz` has 30 missing entries; imputed using training-fold median inside `Pipeline`.

---

## 3. GPU Training Dataset Description

- **Source File:** `experiments/performance_prediction/data/gpu_training_dataset.csv`
- **Observations:** **102** GPUs with verified 3DMark Time Spy Graphics scores.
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

- **CPU Pipeline:** `ColumnTransformer` -> `Ridge(alpha=25.0, random_state=42)`.
- **GPU Pipeline:** Same leakage-safe `ColumnTransformer` -> `Ridge(alpha=1.0, random_state=42)`.

---

## 7. Train/Validation Split Methodology

- **Cross-Validation:** `GroupKFold` (`n_splits=5` for CPU, `n_splits=4` for GPU) on `group_id`.
- **Holdout Evaluation:** `GroupShuffleSplit` (`test_size=0.20`, `random_state=42`) on `group_id`.

---

## 8. Group Leakage Prevention

- All preprocessing transformers (`SimpleImputer`, `StandardScaler`, `OneHotEncoder`) are fitted **exclusively inside each training fold** and never on the full dataset.
- Every CV fold and holdout split is programmatically verified via `verify_no_group_leakage` (`train_groups.isdisjoint(val_groups)`), guaranteeing that no CPU socket platform or GPU silicon die leaks across train and validation partitions.

---

## 9. Cross-Validation Results

| Model | CV Folds | CV R² (Mean ± Std) | CV MAE (Mean ± Std) | CV RMSE (Mean ± Std) | OOF R² | OOF MAE |
|---|---:|---:|---:|---:|---:|---:|
| CPU Ridge (alpha=25.0) | 5 | 0.9100 ± 0.0443 | 3,200.7 ± 1,817.0 | 4,372.6 ± 2,736.3 | 0.9156 | 3,086.7 |
| GPU Ridge (alpha=1.0) | 4 | 0.9327 ± 0.0265 | 1,872.8 ± 542.0 | 2,343.4 ± 767.5 | 0.9360 | 1,871.4 |

---

## 10. Holdout Metrics

| Model | Train / Test Samples | Held-Out Groups | Holdout MAE | Holdout RMSE | Holdout R² |
|---|---:|---|---:|---:|---:|
| CPU Ridge (alpha=25.0) | 143 / 65 | `amd_am4, amd_swrx8, intel_lga1851` | 1,783.6 | 2,955.3 | 0.9531 |
| GPU Ridge (alpha=1.0) | 89 / 13 | `amd_rdna1_navi14, amd_rdna2_navi22, amd_rdna4_navi48, nvidia_blackwell_gb202, nvidia_blackwell_gb203, nvidia_blackwell_gb207, nvidia_pascal_gp107, nvidia_turing_tu106` | 2,441.3 | 2,883.4 | 0.9468 |

**GPU Holdout Note:** On the deterministic `GroupShuffleSplit(random_state=42)` holdout across 13 held-out GPUs (`amd_rdna1_navi14, amd_rdna2_navi22, amd_rdna4_navi48, nvidia_blackwell_gb202, nvidia_blackwell_gb203, nvidia_blackwell_gb207, nvidia_pascal_gp107, nvidia_turing_tu106`, target std **12,504.6 pts** vs full dataset std **9,762.2 pts**), GPU Ridge achieves Holdout R² = **0.9468** and Holdout MAE = **2,441.3 pts** (vs DummyRegressor MAE = 10,525.2 pts).

---

## 11. Baseline Comparisons (DummyRegressor Mean)

| Model | Ridge CV MAE | Dummy CV MAE | Ridge Holdout MAE | Dummy Holdout MAE | Ridge CV R² | Dummy CV R² |
|---|---:|---:|---:|---:|---:|---:|
| CPU | 3,200.7 | 13,045.8 | 1,783.6 | 12,132.7 | 0.9100 | -0.9652 |
| GPU | 1,872.8 | 8,030.5 | 2,441.3 | 10,525.2 | 0.9327 | -0.1662 |

---

## 12. Actual vs Predicted Plots

Generated from out-of-fold GroupKFold validation predictions in `experiments/performance_prediction/reports/`:
- `cpu_actual_vs_predicted.svg`
- `gpu_actual_vs_predicted.svg`

---

## 13. Residual Analysis

Generated from out-of-fold GroupKFold validation residuals (`actual - predicted`):
- `cpu_residuals.svg` & `cpu_error_distribution.svg` — CPU OOF MAE: **3,086.7 pts**, 80th percentile abs error: **4,556.6 pts**.
- `gpu_residuals.svg` & `gpu_error_distribution.svg` — GPU OOF MAE: **1,871.4 pts**, 80th percentile abs error: **2,554.5 pts**.

---

## 14. Feature Importance Results

### CPU Feature Importance (Grouped OOF Permutation + Ridge Coefficients)

| feature | feature_type | encoded_levels | oof_perm_r2_drop_mean | oof_perm_r2_drop_std | oof_perm_mae_increase | ridge_coef_signed | ridge_coef_magnitude |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cores | numeric | 1 | 0.2527 | 0.0950 | 2,868.2 | 5,569.0 | 5,569.0 |
| threads | numeric | 1 | 0.1739 | 0.0793 | 1,997.5 | 4,988.8 | 4,988.8 |
| boost_clock_ghz | numeric | 1 | 0.1418 | 0.1118 | 1,712.4 | 3,522.1 | 3,522.1 |
| tdp_w | numeric | 1 | 0.0906 | 0.0329 | 1,327.8 | 3,485.9 | 3,485.9 |
| base_clock_ghz | numeric | 1 | 0.0131 | 0.0143 | 176.3 | -696.3 | 696.3 |
| brand | categorical (grouped) | 2 | 0.0019 | 0.0037 | 50.3 | nan | 1,523.8 |
| socket | categorical (grouped) | 11 | 0.0000 | 0.0000 | 0.0000 | nan | 2,804.5 |
| ram_type | categorical (grouped) | 3 | -0.0011 | 0.0208 | 122.1 | nan | 2,643.2 |

### GPU Feature Importance (Grouped OOF Permutation + Ridge Coefficients)

| feature | feature_type | encoded_levels | oof_perm_r2_drop_mean | oof_perm_r2_drop_std | oof_perm_mae_increase | ridge_coef_signed | ridge_coef_magnitude |
| --- | --- | --- | --- | --- | --- | --- | --- |
| memory_bandwidth_gbps | numeric | 1 | 0.4377 | 0.1173 | 2,935.2 | 4,285.3 | 4,285.3 |
| board_power_w | numeric | 1 | 0.2154 | 0.0421 | 2,040.3 | 3,551.2 | 3,551.2 |
| boost_clock_mhz | numeric | 1 | 0.0419 | 0.0163 | 402.5 | 934.3 | 934.3 |
| vram_gb | numeric | 1 | 0.0383 | 0.0146 | 465.8 | 1,206.5 | 1,206.5 |
| architecture | categorical (grouped) | 13 | 0.0153 | 0.0057 | 215.5 | nan | 5,886.3 |
| memory_bus_width_bits | numeric | 1 | 0.0093 | 0.0136 | 127.7 | -727.3 | 727.3 |
| memory_type | categorical (grouped) | 4 | 0.0028 | 0.0102 | 83.4 | nan | 1,517.2 |
| base_clock_mhz | numeric | 1 | 0.0022 | 0.0039 | 11.7 | -168.6 | 168.6 |
| chipmaker | categorical (grouped) | 3 | -0.0004 | 0.0025 | -9.0000 | nan | 411.9 |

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
2. **GPU Sample Size & Sparse Dies:** 102 GPU observations across 38 silicon dies; single-die architectures (`Maxwell`, `RDNA 1`, `Pascal`, `Xe2-HPG`) still carry elevated cross-architecture uncertainty (`LIMITED EVIDENCE`).
3. **Unmodeled Hardware Factors:** Cache sizes (e.g. AMD 3D V-Cache), shader/CUDA core counts, and power-limit throttling are not explicit features in the current schema.

---

## 17. Model Version Information

- **CPU Model:** `buildwise_cpu_perf_regressor_v1` | Artifact SHA-256: `f4b51d3232d040e0...` | Trained: `2026-12-08T04:14:07.863888+00:00`
- **GPU Model:** `buildwise_gpu_perf_regressor_v1` | Artifact SHA-256: `345ca9c263f58718...` | Trained: `2026-12-08T04:14:11.771562+00:00`
