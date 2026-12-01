# BuildMate — Intelligent PC Component Recommendation & Upgrade Platform

**BuildMate** is a modern, full-stack, AI-powered PC component recommendation and upgrade intelligence system tailored for the Indian hardware market with verified INR pricing.

Designed for college project reviews, academic demonstrations, and real-world PC building, BuildMate features:
- **Interactive Visual Canvas:** Desert Modern top-to-bottom vertical spine-and-branch React Flow hardware workflow canvas (`#F4EBDD` sandstone surface, terracotta flow connectors `#B34230`, and crisp component cards).
- **Dependency-Aware Upgrade Mode:** Detects multi-component hardware bottlenecks (e.g., GPU upgrades requiring higher-wattage PSU replacements; CPU upgrades requiring new socket Motherboards and DDR5 RAM) and retains reusable parts at ₹0.
- **Supervised ML Performance Prediction:** Serialized scikit-learn Ridge Regression models predicting Cinebench R23 Multi-Core scores (CPU, `alpha=25.0`) and 3DMark Time Spy Graphics scores (GPU, `alpha=0.1`), paired with empirical reliability classification and `p05–p95` workload scoring (`v1.1`).
- **Curated Production Datasets:** `1,072` production catalog components (`987 ACTIVE + 85 UNKNOWN`, all `100%` eligible for new purchases with verified Indian listings and valid INR prices; `136` discontinued/unpriced legacy records archived under `archive/catalog_excluded/`), `1,131` Indian retail price observations, and `235` operational empirical benchmarks (`139` CPU / `96` GPU, plus `41` archived CPU benchmarks and `28` CPU expansion rows preserving all `208` CPU / `96` GPU ML training records).
- **Publication-Ready Exports:** One-click downloadable PDF and CSV reports with component roles, specs, prices, and compatibility justifications.
- **Dual Interface:** Modern React frontend (powered by FastAPI) and legacy Streamlit analytical application.

---

## 1. System Architecture

```mermaid
flowchart LR
    subgraph Frontend ["React + Vite Frontend (Port 5173 / 8000)"]
        UI["React Router UI"]
        Canvas["React Flow Workflow Canvas"]
        Panel["Properties & Swap Panel"]
        Exports["PDF / CSV Downloader"]
    end

    subgraph Backend ["FastAPI Backend (Port 8000)"]
        API["FastAPI REST Endpoints"]
        Recommender["Staged Recommendation Engine"]
        DepResolver["Bounded Multi-Component Dependency Loop"]
        Compat["Deterministic Compatibility Engine"]
        MLService["ML Performance Prediction Service"]
        Storage["SQLite Persistence (buildmate_projects.db)"]
        Exporters["ReportLab PDF & CSV Exporters"]
    end

    subgraph Datasets ["Production Datasets & Trained Artifacts"]
        Comps["data/components.csv (1,072 priced eligible components)"]
        MktStatus["data/component_market_status.csv (1,072 lifecycle records)"]
        Prices["data/prices.csv (1,131 price observations)"]
        Benchmarks["data/benchmarks.csv (235 operational benchmarks)"]
        Enrich["data/ml/ (GPU specs & CPU expansion)"]
        CPUModel["experiments/performance_prediction/models/best_cpu_pipeline.joblib"]
        GPUModel["experiments/performance_prediction/models/best_gpu_pipeline.joblib"]
    end

    UI --> API
    Canvas --> API
    Panel --> API
    Exports --> API

    API --> Recommender
    API --> Exporters
    API --> Storage

    Recommender --> Compat
    Recommender --> DepResolver
    Recommender --> MLService

    Compat --> Datasets
    Recommender --> Datasets
    MLService --> CPUModel
    MLService --> GPUModel
```

---

## 2. Requirements & Prerequisites

To run BuildMate on another Windows laptop, ensure the following software is installed:

1. **Operating System:** Windows 10 or Windows 11 (64-bit).
2. **Python:** Python 3.10, 3.11, or 3.12 ([Download Python](https://www.python.org/downloads/)).
   > *During Python installation, ensure you check **"Add Python to PATH"**.*
3. **Node.js & npm:** Node.js v18, v20, or v22 LTS ([Download Node.js](https://nodejs.org/)).
4. **Git:** Git for Windows ([Download Git](https://git-scm.com/)).

---

## 3. Fresh Windows Installation & Setup Guide

Open **Command Prompt (`cmd`)** or **PowerShell** and follow these steps:

### Step 1: Clone the Repository
```bat
git clone https://github.com/1nishanth-s/apple2.git
cd apple2
```

### Step 2: Set Up Python Virtual Environment
```bat
python -m venv .venv
```

Activate the virtual environment:
- In **Command Prompt (`cmd`)**:
  ```bat
  .venv\Scripts\activate.bat
  ```
- In **PowerShell**:
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
  *(If PowerShell displays an execution policy error, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first).*

Upgrade `pip` and install all required Python dependencies:
```bat
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 3: Set Up the React Frontend
Open a new terminal window, navigate to the `frontend/` directory, and install locked npm packages:
```bat
cd frontend
npm ci
```

Build the production frontend bundle:
```bat
npm run build
```

*(Automated option on Windows PowerShell: run `.\scripts\setup_windows.ps1` to execute Steps 2–3 and validate datasets automatically, then run `.\scripts\start_windows.ps1` to start the platform).*

---

## 4. Running the Application

### Option A: Modern Full-Stack Platform (FastAPI + React Canvas) — Recommended

BuildMate's FastAPI backend serves the compiled React application directly and automatically initializes SQLite (`data/buildmate_projects.db`) on startup:

1. In the repository root with `.venv` active (or via `.\scripts\start_windows.ps1`):
   ```bat
   .venv\Scripts\python.exe -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
   ```
2. Open your web browser and navigate to:
   - App UI: `http://127.0.0.1:8000/`
   - Interactive API Docs: `http://127.0.0.1:8000/docs`
   - Health Check: `http://127.0.0.1:8000/api/health`

*(Optional for Frontend Developers: run `npm run dev` inside `frontend/` and open `http://localhost:5173/` with Vite proxying `/api` to port `8000`).*

### Option B: Streamlit Analytical Dashboard

To run the standalone analytical Streamlit dashboard:
```bat
.venv\Scripts\python.exe -m streamlit run app.py
```
Open `http://localhost:8501/` in your browser.

---

## 5. Machine Learning Models & Datasets

### Serialized Models
BuildMate uses pre-trained scikit-learn Ridge Regression pipelines serialized with `joblib`:
- **CPU Multi-Core Pipeline:** `experiments/performance_prediction/models/best_cpu_pipeline.joblib`  
  *Algorithm:* Ridge Regression ($\alpha=25.0$ with engineered socket/core/DDR5 features)  
  *Target:* Cinebench R23 Multi-Core benchmark points (`208` observations across `11` socket groups).
- **GPU Graphics Pipeline:** `experiments/performance_prediction/models/best_gpu_pipeline.joblib`  
  *Algorithm:* Ridge Regression ($\alpha=0.1$)  
  *Target:* 3DMark Time Spy Graphics benchmark score (`96` training observations across `38` physical silicon die groups; `168 / 168` production catalog GPUs ML-enriched with verified specs).

### Production Datasets
- `data/components.csv`: `1,072` production hardware components across 8 categories (CPU, GPU, Motherboard, RAM, PSU, Cooler, Case, Storage).
- `data/component_market_status.csv`: `1,072` lifecycle & Indian retail eligibility records (`987 ACTIVE`, `85 UNKNOWN`; `100%` `VERIFIED_INDIAN_LISTING`).
- `data/prices.csv`: `1,131` verified Indian retailer price observations & structured planning estimates (`100.0%` unique-component price coverage across all `1,072` production components).
- `data/benchmarks.csv`: `235` operational Cinebench R23 (`139`) and 3DMark Time Spy (`96`) benchmark records (with `41` excluded-CPU benchmarks preserved in `archive/catalog_excluded/` for full `208`-row ML reproducibility and Upgrade Mode baselines).
- `data/ml/`: Canonical GPU hardware specifications ([gpu_specifications_v1.csv](data/ml/gpu_specifications_v1.csv)) and CPU benchmark expansion ([cpu_benchmark_expansion_v1.csv](data/ml/cpu_benchmark_expansion_v1.csv)).

## Documentation
- [docs/PROJECT_FILE_MAP.md](docs/PROJECT_FILE_MAP.md) — Folder structure, file index, model & dataset locations
- [docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md) — Capabilities & system summary
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — Backend, recommender, ML, and frontend architecture
- [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) — Canonical datasets & consolidation notes
- [docs/ML_DOCUMENTATION.md](docs/ML_DOCUMENTATION.md) — Regression pipelines, metrics, reliability & workload scoring
- [docs/DEVELOPMENT_HISTORY.md](docs/DEVELOPMENT_HISTORY.md) — Phases 1–31 milestone summary
- [INSTALLATION.md](INSTALLATION.md) — Windows installation, PowerShell scripts & troubleshooting

---

## 6. Running Tests & Data Validation

### Dataset & Inference Checks
```bat
.venv\Scripts\python.exe validate_data.py
.venv\Scripts\python.exe experiments\performance_prediction\inference.py
```

### Backend Unit & Integration Tests
Runs the complete test suite covering dataset validation, compatibility engine, staged recommender, workload scoring, ML integration, SQLite persistence, PDF/CSV exporters, and market eligibility:
```bat
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Frontend Unit Tests (Vitest)
```bat
cd frontend
npm run test
```

### End-to-End Browser Tests (Playwright)
Verifies the complete browser journey across Build Mode, Upgrade Mode, component replacement, budget tracker, SQLite persistence, and export downloads:
```bat
cd frontend
npx playwright test
```

---

## 7. Key Project Modules

- `src/api/main.py`: FastAPI application, CORS middleware, REST endpoints, and static file serving.
- `src/recommender/staged_recommender.py`: Staged recommendation engine, bounded multi-component dependency loop, and React Flow graph construction.
- `src/compatibility.py`: Deterministic compatibility evaluation rules (socket, memory generation, clearance, power).
- `src/performance_service.py`: Wrapper for supervised CPU and GPU ML predictions.
- `src/storage/db.py`: Local SQLite persistence (`buildmate_projects.db`) with automatic table initialization.
- `src/export/`: ReportLab PDF exporter and Excel-compatible CSV exporter.
- `frontend/src/pages/WorkflowCanvas.tsx`: Interactive vertical spine workflow canvas with live budget tracker and properties panel.
- `frontend/src/components/nodes/WorkflowNode.tsx`: Custom React Flow nodes displaying component status, upgrade roles, and specs.

---

## 8. License & Provenance

BuildMate builds upon public hardware specifications and open benchmark datasets. Retailer price observations represent dated snapshots from Indian retailers to ensure reproducible and deterministic recommendations without live scraping dependencies.
