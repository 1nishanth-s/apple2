# BuildMate — Project Overview

**Version:** 1.0  
**Target Market:** Indian Desktop PC Hardware Market (INR pricing & verified Indian retail listings)

BuildMate is a full-stack PC build recommendation and upgrade intelligence platform combining deterministic hardware compatibility validation, curated Indian retail pricing, lifecycle/market-eligibility enforcement, and supervised Machine Learning benchmark prediction.

## Core Capabilities

1. **Build Mode (2-Input Complete PC Synthesis):**
   - Takes **Primary Usage** (`Gaming`, `Productivity`, `General Purpose` and mapped aliases) and **Total Budget (INR)**.
   - Uses a clean `1,072`-component production catalog (`987 ACTIVE`, `85 UNKNOWN`, `100%` priced with `VERIFIED_INDIAN_LISTING` evidence), archiving `136` discontinued/unpriced records for legacy Upgrade Mode baselines.
   - Optimizes workload-weighted CPU/GPU allocation (`workload_scoring.py`) while enforcing full compatibility across CPU, Motherboard, RAM, GPU, Storage, PSU, Cooler, and Case.
2. **Upgrade Mode (Dependency-Aware Hardware Replacement):**
   - Evaluates existing PC hardware (including preserving legacy `DISCONTINUED` components at ₹0 as `installed`).
   - Proposes active CPU, GPU, RAM, or Storage replacements based on the user's upgrade goal and budget.
   - Executes a bounded dependency resolution loop (max 3 passes) to automatically replace incompatible retained parts (e.g., PSU wattage headroom, Motherboard socket, DDR4 vs DDR5 RAM) and quantifies before/after CPU, GPU, and overall workload score deltas.
3. **Supervised ML Benchmark Prediction & Reliability Guardrails:**
   - **CPU Model:** `Ridge Regression (alpha=25.0)` predicting Cinebench R23 Multi-Core points.
   - **GPU Model:** `Ridge Regression (alpha=0.1)` predicting 3DMark Time Spy Graphics points.
   - Outputs explicit dataset-coverage classifications (`SUPPORTED`, `LIMITED EVIDENCE`, `OUTSIDE TRAINING RANGE`, `UNSUPPORTED`), empirically calibrated OOF error bands, and top spec drivers without fabricating missing specs or overriding deterministic compatibility.
4. **Interactive React Flow Canvas & Exports:**
   - Desert Modern vertical spine node-edge workflow graph (`WorkflowCanvas.tsx`), hardware/ML inspector (`PropertiesPanel.tsx`), dynamic component replacement (`/api/workflow/{project_id}/replace-component`, blocking `DISCONTINUED` swaps), automatic SQLite project/history persistence (`data/buildmate_projects.db`), and downloadable PDF / Excel-compatible UTF-8-SIG CSV reports.
   - Preserved standalone Streamlit analytics dashboard (`app.py`).

## Documentation Index

- [PROJECT_FILE_MAP.md](PROJECT_FILE_MAP.md) — Folder layout, module map, model paths, and dataset locations.
- [ARCHITECTURE.md](ARCHITECTURE.md) — System architecture, API surface, recommender pipeline, and frontend structure.
- [DATA_DICTIONARY.md](DATA_DICTIONARY.md) — Canonical datasets, schemas, consolidation decisions, and integrity rules.
- [ML_DOCUMENTATION.md](ML_DOCUMENTATION.md) — Feature pipelines, GroupKFold validation metrics, reliability, and workload scoring.
- [DEVELOPMENT_HISTORY.md](DEVELOPMENT_HISTORY.md) — Summary of Phases 1–31 milestones.
- [INSTALLATION.md](../INSTALLATION.md) — Fresh Windows installation, scripts, commands, and troubleshooting.
