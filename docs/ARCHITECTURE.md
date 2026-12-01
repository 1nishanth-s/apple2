# BuildWise-AI — System Architecture

```mermaid
flowchart LR
    UI["React + Vite SPA (frontend/src)"] --> API["FastAPI REST API (src/api/main.py)"]
    ST["Streamlit App (app.py)"] --> CORE

    subgraph CORE ["Core Recommendation & Intelligence Engine"]
        REC["Staged Recommender & Dependency Loop (src/recommender/staged_recommender.py)"]
        CAT["CatalogService (src/recommender/catalog_data.py)"]
        COMP["Deterministic Compatibility Engine (src/compatibility.py & src/recommender/evaluator.py)"]
        WKS["Workload Scoring v1.1 (src/recommender/workload_scoring.py)"]
        PERF["Performance Service (src/performance_service.py)"]
    end

    subgraph ML ["Supervised ML Layer (experiments/performance_prediction/)"]
        SVC["PerformancePredictionService (service.py)"]
        REL["Reliability & OOD Classifier (reliability.py)"]
        EXP["OOF Permutation Explainability (explainability.py)"]
        MOD["Serialized Pipelines & Profiles (models/*.joblib, *.json)"]
    end

    subgraph DATA ["Canonical Datasets & Persistence"]
        CSV["data/components.csv, prices.csv, benchmarks.csv, component_market_status.csv"]
        MLCSV["data/ml/gpu_specifications_v1.csv, cpu_benchmark_expansion_v1.csv"]
        DB["SQLite Persistence (src/storage/db.py -> data/buildwise_projects.db)"]
        OUT["ReportLab PDF & CSV Exporters (src/export/)"]
    end

    API --> REC
    API --> DB
    API --> OUT
    REC --> CAT
    REC --> COMP
    REC --> WKS
    REC --> PERF
    PERF --> SVC
    SVC --> REL
    SVC --> EXP
    SVC --> MOD
    CAT --> CSV
    SVC --> MLCSV
```

## Runtime Layers

1. **FastAPI Backend (`src/api/main.py`):**
   - Initializes SQLite tables automatically on startup (`init_db()`).
   - Serves compiled React static assets (`frontend/dist/`) on `http://127.0.0.1:8000/`.
   - Key endpoints:
     - `GET /api/health`, `GET /api/ml/models`
     - `GET /api/catalog/summary` (returns `1,072` distinct production components, `1,131` price observations, `235` benchmarks, and ML readiness)
     - `GET /api/catalog/components` (returns eligible priced production components filtered by category/search)
     - `POST /api/build/recommend`, `POST /api/upgrade/recommend`
     - `POST /api/workflow/{project_id}/replace-component` (restricts replacements strictly to operational catalog components)
     - `GET/POST/DELETE /api/projects*`, `GET /api/history`
     - `GET /api/export/{project_id}/pdf`, `GET /api/export/{project_id}/csv`
2. **Staged Recommender (`src/recommender/staged_recommender.py`):**
   - `_get_priced_catalog()` filters out `DISCONTINUED` components and unverified Indian listings during new builds, replacement target selection, alternatives search (`_find_alternatives`), and dependency repair (`_find_compatible_dependency_candidate`).
   - Deterministic compatibility (`src/compatibility.py`) returns explicit 3-state evaluations (`compatible`, `incompatible`, `unknown`) independent of retail availability and pricing.
3. **Frontend (`frontend/src/`):**
   - Built with React 18, TypeScript, Tailwind CSS, Vite, and `@xyflow/react`.
   - Pages: `Dashboard.tsx`, `BuildDetails.tsx`, `UpgradeDetails.tsx`, `WorkflowCanvas.tsx`, `MyBuilds.tsx`, `MyUpgrades.tsx`, `History.tsx`, `Settings.tsx`.
   - End-to-end tested with Vitest (`npm run test`) and Playwright Chromium (`npx playwright test`).
4. **Utility Scripts (`scripts/`):**
   - `scripts/setup_windows.ps1` & `scripts/start_windows.ps1`: Fresh Windows `.venv`, `pip`, `npm ci`, `npm run build`, and Uvicorn/Streamlit launch helpers.
   - `scripts/ml/consolidate_gpu_specs.py` & `scripts/ml/prepare_ml_datasets.py`: Canonical ML dataset generation and SHA-256 verification.
   - `validate_data.py`: Standalone dataset schema and cross-reference validation CLI.
