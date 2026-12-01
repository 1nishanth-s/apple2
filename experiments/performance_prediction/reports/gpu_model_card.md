# Model Card — BuildWise-AI GPU Performance Predictor

- **Model ID:** `buildwise_gpu_perf_regressor_v1`
- **Algorithm:** Ridge Regression (alpha=0.1)
- **Target:** `timespy_graphics_score` (3DMark Time Spy Graphics Score, pts)
- **Trained At (UTC):** `2026-11-28T06:25:05.222859+00:00`
- **Artifact:** `experiments/performance_prediction/models/best_gpu_pipeline.joblib` (SHA-256: `5c8828081f8b6c12a5610d18c4258e3936873007790a4181f3ae43c3727399d9`)
- **Dataset:** `gpu_training_dataset.csv` (96 observations, 38 physical silicon die groups, SHA-256: `8a82001a3beb13cc2946eba4821de2c39a3694e2121020cedba9e58bec805184`)
- **Features (9):** `vram_gb`, `memory_bus_width_bits`, `memory_bandwidth_gbps`, `base_clock_mhz`, `boost_clock_mhz`, `board_power_w`, `architecture`, `chipmaker`, `memory_type`
- **Validation (5-Fold GroupKFold):** R² = 0.8893 ± 0.0653, MAE = 1,858.1 pts, RMSE = 2,243.5 pts (vs Dummy MAE = 7,145.4 pts)
- **Holdout (GroupShuffleSplit, 13 GPUs):** MAE = 2,072.3 pts, RMSE = 2,412.8 pts, R² = 0.9628
- **OOF Error Range:** MAE = 1,848.0 pts, 80th pct abs error = 2,599.5 pts
- **Top Influential Features (OOF Permutation R² Drop):** memory_bandwidth_gbps (+0.506), board_power_w (+0.501), architecture (+0.274)
- **Intended Use & Limitations:** Estimates relative 3DMark Time Spy Graphics performance for discrete desktop GPUs within observed specs (2–32 GB VRAM, 64–512-bit bus, 53–575 W TGP). Covers 96 verified GPUs across 38 dies; single-die legacy/entry architectures (Maxwell, RDNA 1, Pascal, Xe2-HPG) carry elevated cross-architecture uncertainty (`LIMITED EVIDENCE`).
