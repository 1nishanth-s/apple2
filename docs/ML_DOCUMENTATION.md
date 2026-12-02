# BuildMate — Machine Learning & Workload Scoring Documentation

## 1. Production Regression Pipelines

| Property | CPU Pipeline | GPU Pipeline |
| --- | --- | --- |
| Target Metric | Cinebench R23 Multi-Core Points | 3DMark Time Spy Graphics Score |
| Serialized Artifact | `experiments/performance_prediction/models/best_cpu_pipeline.joblib` | `experiments/performance_prediction/models/best_gpu_pipeline.joblib` |
| Metadata File | `experiments/performance_prediction/models/cpu_model_metadata.json` | `experiments/performance_prediction/models/gpu_model_metadata.json` |
| Algorithm | `Ridge Regression (alpha=25.0)` | `Ridge Regression (alpha=0.1)` |
| Training Samples & Groups | `208` samples · `11` socket groups | `96` samples · `38` physical silicon die groups |
| Predictive Features | `cores`, `threads`, `boost_clock_ghz`, `base_clock_ghz`, `tdp_w`, `brand`, `socket`, `ram_type` + engineered (`threads_per_core`, `cores_x_boost`, `threads_x_boost`, `log_cores`, `is_ddr5_platform`, `tdp_per_core`) | `vram_gb`, `memory_bus_width_bits`, `memory_bandwidth_gbps`, `base_clock_mhz`, `boost_clock_mhz`, `board_power_w`, `architecture`, `chipmaker`, `memory_type` |
| Leakage Guardrails | Strictly excludes price, seller, URLs, `component_id`, `benchmark_id`, and targets | Strictly excludes price, seller, URLs, `component_id`, `benchmark_id`, and targets |
| 5-Fold `GroupKFold` CV | R² = **0.921** · MAE = **2,871.0** pts · RMSE = **3,996.8** pts | R² = **0.889** · MAE = **1,858.1** pts · RMSE = **2,243.5** pts |
| Group Holdout (`GroupShuffleSplit`) | R² = **0.971** · MAE = **1,366.7** pts · (`65` samples, `3` unseen socket groups) | R² = **0.963** · MAE = **2,072.3** pts · (`13` samples, `8` unseen die groups) |

Active model cards and diagnostic plots reside in [experiments/performance_prediction/reports/](../experiments/performance_prediction/reports/model_evaluation_report.md):
- [cpu_model_card.md](../experiments/performance_prediction/reports/cpu_model_card.md)
- [gpu_model_card.md](../experiments/performance_prediction/reports/gpu_model_card.md)
- [model_evaluation_report.md](../experiments/performance_prediction/reports/model_evaluation_report.md)

## 2. Prediction Coverage & Reliability Classification (`reliability.py`)

Using `experiments/performance_prediction/models/reliability_profiles.json`:
- `SUPPORTED`: Numeric features inside training range and well-represented categorical values (`>= 5` training observations).
- `LIMITED EVIDENCE`: Numeric features inside range, paired with rarer categories (`< 5` observations, e.g., `Xe-HPG`, `RDNA 4`, uncommon sockets).
- `OUTSIDE TRAINING RANGE`: Valid specification vector extrapolating outside documented training bounds (e.g., `48 GB` workstation VRAM, `720 MHz` SFF base clock, `50W` Arc Pro A40).
- `UNSUPPORTED`: Missing required specifications or non-positive prediction; BuildMate never fabricates specs (`168 / 168` production catalog GPUs covered, including `150` `ACTIVE` and `18` `UNKNOWN`-lifecycle `VERIFIED_INDIAN_LISTING` GPUs; archived unenriched GPUs honestly remain `UNSUPPORTED`).

## 3. Workload-Aware Performance Scoring (`workload_scoring.py`)

Normalization version `v1.1-p05-p95-clipped` maps CPU and GPU predicted scores onto `[0, 100]` using clipped p05–p95 bounds (`CPU: 3,539.5–43,495.5`, `GPU: 3,541.8–29,669.2`) and computes weighted workload indices:
- **Gaming:** `0.30 × CPU_index + 0.70 × GPU_index`
- **Productivity:** `0.70 × CPU_index + 0.30 × GPU_index`
- **General Purpose:** `0.50 × CPU_index + 0.50 × GPU_index`

## 4. Experimental Challenger Evaluation (`RandomForestRegressor`)

- **Why Random Forest was tested:** To evaluate whether a non-linear tree ensemble (`RandomForestRegressor(n_estimators=200, max_depth=12, min_samples_leaf=2, random_state=42)`) could capture non-linear hardware interactions better than regularized linear regression on the `208` CPU and `96` GPU benchmark datasets.
- **Training & Comparison Protocol:** Trained via `experiments/performance_prediction/train_challenger_rf.py` using the exact same feature sets, leakage guardrails, 5-fold `GroupKFold`, and `GroupShuffleSplit(test_size=0.2, random_state=42)` holdout splits as Ridge Regression.
- **Actual Results:**
  - **CPU (Cinebench R23 Multi-Core):** Ridge Regression achieved CV **R² = 0.921** (MAE = `2,871.0`, RMSE = `3,996.8`) and Holdout **R² = 0.971** (MAE = `1,366.7`), outperforming Random Forest (CV **R² = 0.883**, MAE = `3,569.1`, RMSE = `5,163.0`; Holdout **R² = 0.969**, MAE = `1,694.8`).
  - **GPU (3DMark Time Spy Graphics):** Ridge Regression achieved CV **R² = 0.889** (MAE = `1,858.1`, RMSE = `2,243.5`) and Holdout **R² = 0.963** (MAE = `2,072.3`), outperforming Random Forest (CV **R² = 0.781**, MAE = `2,630.6`, RMSE = `3,455.0`; Holdout **R² = 0.785**, MAE = `4,585.1`).
- **Production Decision:** **Ridge Regression remains the active production model** for both CPU and GPU because it generalizes more reliably across unseen socket and silicon die groups; Random Forest is retained strictly as an experimental challenger in the AI Model Lab.

## 4. Reproducing Datasets & Running Inference

```powershell
# Verify dataset generation matches metadata SHA-256 checksums
.\.venv\Scripts\python.exe scripts\ml\prepare_ml_datasets.py

# Run CPU & GPU prediction smoke tests
.\.venv\Scripts\python.exe experiments\performance_prediction\inference.py
```
