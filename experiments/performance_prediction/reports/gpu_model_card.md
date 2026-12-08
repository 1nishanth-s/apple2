# Model Card — BuildWise-AI GPU Performance Predictor

- **Model ID:** `buildwise_gpu_perf_regressor_v1`
- **Algorithm:** Ridge Regression (alpha=1.0)
- **Target:** `timespy_graphics_score` (3DMark Time Spy Graphics Score, pts)
- **Trained At (UTC):** `2026-12-08T04:14:11.771562+00:00`
- **Artifact:** `experiments/performance_prediction/models/best_gpu_pipeline.joblib` (SHA-256: `345ca9c263f58718d427c059e9f936accb42525f0e87faf0cb29500dfad2048c`)
- **Dataset:** `gpu_training_dataset.csv` (102 observations, 38 physical silicon die groups, SHA-256: `855811d30ec0618929f7dbbafbf94afda61f4bfe5594b58ff7ca3e7633b42e9f`)
- **Features (9):** `vram_gb`, `memory_bus_width_bits`, `memory_bandwidth_gbps`, `base_clock_mhz`, `boost_clock_mhz`, `board_power_w`, `architecture`, `chipmaker`, `memory_type`
- **Validation (4-Fold GroupKFold):** R² = 0.9327 ± 0.0265, MAE = 1,872.8 pts, RMSE = 2,343.4 pts (vs Dummy MAE = 8,030.5 pts)
- **Holdout (GroupShuffleSplit, 13 GPUs):** MAE = 2,441.3 pts, RMSE = 2,883.4 pts, R² = 0.9468
- **OOF Error Range:** MAE = 1,871.4 pts, 80th pct abs error = 2,554.5 pts
- **Top Influential Features (OOF Permutation R² Drop):** memory_bandwidth_gbps (+0.438), board_power_w (+0.215), boost_clock_mhz (+0.042)
- **Intended Use & Limitations:** Estimates relative 3DMark Time Spy Graphics performance for discrete desktop GPUs within observed specs (2–32 GB VRAM, 64–512-bit bus, 53–575 W TGP). Covers 102 verified GPUs across 38 dies; single-die legacy/entry architectures (Maxwell, RDNA 1, Pascal, Xe2-HPG) carry elevated cross-architecture uncertainty (`LIMITED EVIDENCE`).
