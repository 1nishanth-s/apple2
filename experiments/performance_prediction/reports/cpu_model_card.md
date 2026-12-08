# Model Card — BuildWise-AI CPU Performance Predictor

- **Model ID:** `buildwise_cpu_perf_regressor_v1`
- **Algorithm:** Gradient Boosting
- **Target:** `cinebench_r23_multi_core_score` (Cinebench R23 Multi-Core Score, pts)
- **Trained At (UTC):** `2026-12-08T04:28:16.899677+00:00`
- **Artifact:** `experiments/performance_prediction/models/best_cpu_pipeline.joblib` (SHA-256: `48be5fa829e70463a6f1517507b31ba274be27a0eab3e2a8ef4a6dc949d4a158`)
- **Dataset:** `cpu_training_dataset.csv` (208 observations, 11 socket platform groups, SHA-256: `1f01321ebed52f0d0efaea68cda4a6994fd58455797f7186bd03c72a068964f6`)
- **Features (8 inputs + 6 engineered interactions):** `cores`, `threads`, `boost_clock_ghz`, `base_clock_ghz` (median-imputed when missing), `tdp_w`, `brand`, `socket`, `ram_type`
- **Validation (5-Fold GroupKFold):** R² = 0.8748 ± 0.0886, MAE = 3,552.4 pts, RMSE = 4,811.0 pts (vs Dummy MAE = 13,045.8 pts)
- **Holdout (GroupShuffleSplit, 65 CPUs):** R² = 0.9502, MAE = 1,917.7 pts
- **OOF Error Range:** MAE = 3,451.4 pts, 80th pct abs error = 6,070.3 pts
- **Top Influential Features (OOF Permutation R² Drop):** cores (+0.359), boost_clock_ghz (+0.150), tdp_w (+0.090)
- **Intended Use & Limitations:** Estimates relative Cinebench R23 Multi-Core performance for desktop/workstation CPUs within observed specs (2–96 cores, 3.1–6.2 GHz boost, 46–350 W TDP). Does not capture L3/3D V-Cache gaming effects or causal hardware physics.
