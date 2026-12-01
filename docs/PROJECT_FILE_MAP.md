# BuildMate — Project File Map (Version 1.0)

Quick navigation guide for the `apple2` (`BuildMate`) Version 1.0 repository layout.

---

## 1. Repository Root

| File | Purpose |
| --- | --- |
| [README.md](../README.md) | Project overview, system architecture diagram, Windows quickstart, and test guide |
| [INSTALLATION.md](../INSTALLATION.md) | Step-by-step fresh Windows 10/11 setup, launch, and troubleshooting instructions |
| [app.py](../app.py) | Standalone Streamlit analytics dashboard & guided compatibility explorer (`localhost:8501`) |
| [validate_data.py](../validate_data.py) | CLI validator verifying CSV schemas, foreign keys, prices, and market status integrity |
| [requirements.txt](../requirements.txt) | Pinned Python runtime & ML dependencies (`FastAPI`, `uvicorn`, `pandas`, `scikit-learn`, `reportlab`, `streamlit`, etc.) |
| [.env.example](../.env.example) | Optional environment variable template (defaults run out of the box without `.env`) |
| [.gitignore](../.gitignore) | Git exclusion rules for `.venv/`, `node_modules/`, `dist/`, `.db` files, logs, and screenshots |

---

## 2. Backend & Recommendation Engine (`src/`)

| Path | Responsibility |
| --- | --- |
| [src/api/main.py](../src/api/main.py) | FastAPI server, REST endpoints (`/api/health`, `/api/ml/models`, `/api/catalog/*`, `/api/build/recommend`, `/api/upgrade/recommend`, `/api/workflow/*/replace-component`, `/api/projects*`, `/api/history`, `/api/export/*/pdf|csv`), and compiled React SPA serving |
| [src/recommender/catalog_data.py](../src/recommender/catalog_data.py) | `CatalogService` singleton loading `data/` production CSVs (`1,072` components, `1,131` prices, `235` benchmarks, `1,072` market statuses) plus `archive/catalog_excluded/` baselines for Upgrade Mode |
| [src/recommender/staged_recommender.py](../src/recommender/staged_recommender.py) | Build Mode synthesis, Upgrade Mode bottleneck detection, bounded multi-component dependency repair loop, and React Flow graph generation |
| [src/recommender/workload_scoring.py](../src/recommender/workload_scoring.py) | `v1.1-p05-p95-clipped` score normalization and `Gaming` / `Productivity` / `General Purpose` weighting |
| [src/recommender/workload_benchmark_validator.py](../src/recommender/workload_benchmark_validator.py) | Strict schema and comparability validation for paired system workload benchmarks |
| [src/recommender/evaluator.py](../src/recommender/evaluator.py) | Staged candidate ranking and selection helpers |
| [src/compatibility.py](../src/compatibility.py) | Deterministic 3-state hardware compatibility engine (`compatible`, `incompatible`, `unknown`) across sockets, DDR types, GPU length, cooler clearance, and PSU wattage |
| [src/performance_service.py](../src/performance_service.py) | Application wrapper bridging `src/` API/recommender calls to ML inference |
| [src/validator.py](../src/validator.py) | Dataset schema, non-negative finite INR pricing, date format, and referential integrity checker |
| [src/storage/db.py](../src/storage/db.py) | Auto-initializing SQLite storage (`data/buildmate_projects.db`) for saved projects and recommendation history |
| [src/export/pdf_exporter.py](../src/export/pdf_exporter.py) | ReportLab multi-section PDF report generator for Build and Upgrade configurations |
| [src/export/csv_exporter.py](../src/export/csv_exporter.py) | Excel-compatible UTF-8-SIG CSV bill-of-materials and ML score exporter |

---

## 3. Frontend Application (`frontend/`)

| Path | Responsibility |
| --- | --- |
| [frontend/package.json](../frontend/package.json) & [package-lock.json](../frontend/package-lock.json) | React 18, TypeScript, Tailwind CSS, Vite, `@xyflow/react`, Vitest, and Playwright manifests |
| [frontend/src/App.tsx](../frontend/src/App.tsx) | React Router application shell and navigation layout |
| [frontend/src/pages/Dashboard.tsx](../frontend/src/pages/Dashboard.tsx) | Landing dashboard showing **Total Components** (`1,072`), ML model statuses, and recent projects |
| [frontend/src/pages/BuildDetails.tsx](../frontend/src/pages/BuildDetails.tsx) | 2-input Build Mode configuration form (`Primary Usage` and `Total Budget`) |
| [frontend/src/pages/UpgradeDetails.tsx](../frontend/src/pages/UpgradeDetails.tsx) | Upgrade Mode form for existing PC parts, goal, and upgrade budget |
| [frontend/src/pages/WorkflowCanvas.tsx](../frontend/src/pages/WorkflowCanvas.tsx) | Interactive vertical spine `@xyflow/react` workflow canvas & live budget tracker |
| [frontend/src/components/panels/PropertiesPanel.tsx](../frontend/src/components/panels/PropertiesPanel.tsx) | Node inspector showing hardware specs, Indian retailer prices, ML predictions, and replacement selector |
| [frontend/src/components/nodes/WorkflowNode.tsx](../frontend/src/components/nodes/WorkflowNode.tsx) | Custom React Flow node card displaying role badges (`PRIMARY UPGRADE`, `REQUIRED DEPENDENCY`, `RETAINED`) |
| [frontend/src/pages/MyBuilds.tsx](../frontend/src/pages/MyBuilds.tsx), [MyUpgrades.tsx](../frontend/src/pages/MyUpgrades.tsx), [History.tsx](../frontend/src/pages/History.tsx), [Settings.tsx](../frontend/src/pages/Settings.tsx) | Saved build/upgrade library views, recommendation history, and system diagnostics |
| [frontend/src/services/api.ts](../frontend/src/services/api.ts) & [types/index.ts](../frontend/src/types/index.ts) | Typed HTTP client and TypeScript domain interfaces |
| [frontend/src/test/](../frontend/src/test/) & [frontend/e2e/](../frontend/e2e/) | Vitest component tests and Playwright end-to-end browser specs |

---

## 4. Production Datasets & Historical Upgrade Baselines (`data/` & `archive/`)

| Path | Contents | Records |
| --- | --- | ---: |
| [data/components.csv](../data/components.csv) | Production PC hardware specifications across 8 categories (`cpu`, `gpu`, `motherboard`, `ram`, `storage`, `psu`, `cooler`, `case`) | 1,072 |
| [data/prices.csv](../data/prices.csv) | Dated Indian retail INR price observations & planning estimates (`100.0%` coverage of production components) | 1,131 |
| [data/benchmarks.csv](../data/benchmarks.csv) | Empirical Cinebench R23 (`139` CPU) and 3DMark Time Spy (`96` GPU) scores with provenance URLs | 235 |
| [data/component_market_status.csv](../data/component_market_status.csv) | Lifecycle (`987 ACTIVE`, `85 UNKNOWN`) and verified Indian retail listing status (`1,072`) | 1,072 |
| [data/system_workload_benchmarks.csv](../data/system_workload_benchmarks.csv) | Empty verified header for paired end-to-end CPU+GPU system workload benchmarks | Header only |
| [data/ml/gpu_specifications_v1.csv](../data/ml/gpu_specifications_v1.csv) | Canonical verified GPU specifications, silicon die group IDs, and HTTPS sources (`168` GPUs) | 168 |
| [data/ml/cpu_benchmark_expansion_v1.csv](../data/ml/cpu_benchmark_expansion_v1.csv) | External verified Cinebench R23 CPU benchmark expansion records (`28` CPUs) | 28 |
| [archive/catalog_excluded/](../archive/catalog_excluded/) | Archived excluded components (`136`), prices (`30`), CPU benchmarks (`41`), market statuses (`136`), and canonical ID order (`1,208`) preserved strictly for Upgrade Mode legacy hardware lookup and bit-exact ML dataset reproducibility | 5 files |

---

## 5. Supervised ML Models, Training Data & Evaluation (`experiments/`)

| Path | Purpose |
| --- | --- |
| [experiments/performance_prediction/models/best_cpu_pipeline.joblib](../experiments/performance_prediction/models/best_cpu_pipeline.joblib) | Production CPU Ridge Regression pipeline (`alpha=25.0`, Cinebench R23 Multi-Core) |
| [experiments/performance_prediction/models/best_gpu_pipeline.joblib](../experiments/performance_prediction/models/best_gpu_pipeline.joblib) | Production GPU Ridge Regression pipeline (`alpha=0.1`, 3DMark Time Spy Graphics) |
| [experiments/performance_prediction/models/cpu_model_metadata.json](../experiments/performance_prediction/models/cpu_model_metadata.json) | CPU training metrics, schema, feature engineering list, and dataset SHA-256 metadata |
| [experiments/performance_prediction/models/gpu_model_metadata.json](../experiments/performance_prediction/models/gpu_model_metadata.json) | GPU training metrics, schema, feature list, and dataset SHA-256 metadata |
| [experiments/performance_prediction/models/reliability_profiles.json](../experiments/performance_prediction/models/reliability_profiles.json) | Calibrated training bounds & OOD/support thresholds for CPU and GPU inference |
| [experiments/performance_prediction/data/cpu_training_dataset.csv](../experiments/performance_prediction/data/cpu_training_dataset.csv) | Leak-free CPU training matrix (`208` observations across `11` socket groups) |
| [experiments/performance_prediction/data/gpu_training_dataset.csv](../experiments/performance_prediction/data/gpu_training_dataset.csv) | Leak-free GPU training matrix (`96` observations across `38` silicon die groups) |
| [experiments/performance_prediction/service.py](../experiments/performance_prediction/service.py) | Unified ML prediction service combining pipelines, feature extractors, and reliability assessment |
| [experiments/performance_prediction/inference.py](../experiments/performance_prediction/inference.py) | CLI smoke-test & prediction interface (`predict_cpu_performance`, `predict_gpu_performance`) |
| [experiments/performance_prediction/dataset_preparation.py](../experiments/performance_prediction/dataset_preparation.py) | Reproducible training dataset builder from operational + archived sources |
| [experiments/performance_prediction/train.py](../experiments/performance_prediction/train.py), [evaluate.py](../experiments/performance_prediction/evaluate.py), [explainability.py](../experiments/performance_prediction/explainability.py), [reliability.py](../experiments/performance_prediction/reliability.py), [validation.py](../experiments/performance_prediction/validation.py) | Training, GroupKFold validation, permutation explainability, reliability classification, and calibration modules |
| [experiments/performance_prediction/reports/](../experiments/performance_prediction/reports/) | Model cards (`cpu_model_card.md`, `gpu_model_card.md`), evaluation report, metrics CSVs, and diagnostic SVG plots |
| [experiments/cpu_benchmark_regression/](../experiments/cpu_benchmark_regression/), [experiments/performance_tier/](../experiments/performance_tier/), [experiments/price_research/](../experiments/price_research/) | Supporting baseline experiments & price audit utilities exercised by regression test suites (`tests/`) |

---

## 6. Scripts, Tests & Documentation (`scripts/`, `tests/`, `docs/`)

| Folder | Contents |
| --- | --- |
| [scripts/setup_windows.ps1](../scripts/setup_windows.ps1) | Fresh Windows setup helper (`.venv`, `pip install -r requirements.txt`, `validate_data.py`, `npm ci`, `npm run build`) |
| [scripts/start_windows.ps1](../scripts/start_windows.ps1) | Windows launcher for FastAPI (`http://127.0.0.1:8000/`) or Streamlit (`-Streamlit`) |
| [scripts/data/filter_production_catalog.py](../scripts/data/filter_production_catalog.py) | Dynamic operational catalog filter & `archive/catalog_excluded/` generator |
| [scripts/ml/consolidate_gpu_specs.py](../scripts/ml/consolidate_gpu_specs.py) & [prepare_ml_datasets.py](../scripts/ml/prepare_ml_datasets.py) | Canonical GPU specification consolidator and training matrix hash verifier |
| [tests/](../tests/) | Complete backend unit & integration suite (`29` test modules, `293` tests) |
| [docs/](../docs/) | Core documentation: `PROJECT_FILE_MAP.md`, `PROJECT_OVERVIEW.md`, `ARCHITECTURE.md`, `DATA_DICTIONARY.md`, `ML_DOCUMENTATION.md`, `DEVELOPMENT_HISTORY.md` |
