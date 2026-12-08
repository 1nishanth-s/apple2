# Model Card — BuildWise-AI CPU Performance Predictor

- **Model ID:** `buildwise_cpu_perf_regressor_v1`
- **Algorithm:** Ridge Regression (alpha=25.0)
- **Target:** `cinebench_r23_multi_core_score` (Cinebench R23 Multi-Core Score, pts)
- **Trained At (UTC):** `2026-12-08T04:14:07.863888+00:00`
- **Artifact:** `experiments/performance_prediction/models/best_cpu_pipeline.joblib` (SHA-256: `f4b51d3232d040e07ea1fe1bb9662cf1dd83ee83c4c107f4d0dbb8cbe2282102`)
- **Dataset:** `cpu_training_dataset.csv` (208 observations, 11 socket platform groups, SHA-256: `7fa05806bd6cd191cd3378cb156eede7266c464654bcda58f821e8e98eb5e0fd`)
- **Features (8 inputs + 6 engineered interactions):** `cores`, `threads`, `boost_clock_ghz`, `base_clock_ghz` (median-imputed when missing), `tdp_w`, `brand`, `socket`, `ram_type`
- **Validation (5-Fold GroupKFold):** R² = 0.9100 ± 0.0443, MAE = 3,200.7 pts, RMSE = 4,372.6 pts (vs Dummy MAE = 13,045.8 pts)
- **Holdout (GroupShuffleSplit, 65 CPUs):** R² = 0.9531, MAE = 1,783.6 pts
- **OOF Error Range:** MAE = 3,086.7 pts, 80th pct abs error = 4,556.6 pts
- **Top Influential Features (OOF Permutation R² Drop):** cores (+0.253), threads (+0.174), boost_clock_ghz (+0.142)
- **Intended Use & Limitations:** Estimates relative Cinebench R23 Multi-Core performance for desktop/workstation CPUs within observed specs (2–96 cores, 3.1–6.2 GHz boost, 46–350 W TDP). Does not capture L3/3D V-Cache gaming effects or causal hardware physics.
