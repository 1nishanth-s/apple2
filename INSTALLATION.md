# BuildWise-AI — Windows Installation & Setup Guide (v1.0)

This guide provides step-by-step instructions for cloning, installing, validating, and running BuildWise-AI on a fresh Windows 10 or Windows 11 laptop. No existing SQLite database, API key, `.env` secret, `.venv`, or `node_modules` directory is required.

---

## 1. Prerequisites

Install the following on the target Windows machine:

1. **Python 3.10, 3.11, or 3.12 (64-bit, Recommended: Python 3.11 or 3.12)**
   - Download: https://www.python.org/downloads/
   - **Important:** Check **"Add Python to PATH"** during installation.
2. **Node.js (Recommended: v20 LTS or v22 LTS)**
   - Download: https://nodejs.org/
   - Includes `npm` (`package-lock.json` is tracked in `frontend/` for reproducible `npm ci` installs).
3. **Git for Windows**
   - Download: https://git-scm.com/download/win

Verify prerequisites in PowerShell or Command Prompt:
```powershell
python --version
node --version
npm --version
git --version
```

---

## 2. Clone the Repository

```powershell
git clone https://github.com/1nishanth-s/new_apple.git
cd new_apple
```

*(If running from a subfolder repo root, run all commands inside the directory containing `requirements.txt`, `src/`, and `frontend/`).*

---

## 3. Quick Setup (Recommended PowerShell Script)

From the repository root in PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\setup_windows.ps1
```

This creates `.venv`, installs Python dependencies from `requirements.txt`, validates all production CSVs (`validate_data.py`), installs locked frontend packages via `npm ci`, and builds `frontend/dist/`.

---

## 4. Manual Step-by-Step Installation

### Step A: Python Virtual Environment & Dependencies
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
*(In `cmd.exe`, activate with `.venv\Scripts\activate.bat`).*

### Step B: Optional Environment Configuration
The defaults work out-of-the-box without creating `.env`. To customize port or SQLite path:
```powershell
copy .env.example .env
```

### Step C: Frontend Clean Install & Build
Using `npm ci` ensures exact versions from `frontend/package-lock.json`:
```powershell
cd frontend
npm ci
npm run build
cd ..
```

### Step D: Verify Data Integrity & ML Models
```powershell
.\.venv\Scripts\python.exe validate_data.py
.\.venv\Scripts\python.exe experiments\performance_prediction\inference.py
```

---

## 5. Launching the Application

### Option 1: FastAPI + React Workflow Canvas (Recommended)
Run via helper script:
```powershell
.\scripts\start_windows.ps1
```
Or directly:
```powershell
.\.venv\Scripts\python.exe -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

Application URLs:
- **Main UI (React App):** `http://127.0.0.1:8000/`
- **FastAPI Interactive Docs (Swagger):** `http://127.0.0.1:8000/docs`
- **Health Check:** `http://127.0.0.1:8000/api/health`
- **Vite Dev Mode (optional hot-reload):** run `npm run dev` in `frontend/` and open `http://localhost:5173/` while FastAPI runs on port `8000`.

### Option 2: Standalone Streamlit Dashboard
```powershell
.\scripts\start_windows.ps1 -Streamlit
```
Or:
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```
- **Streamlit URL:** `http://localhost:8501/`

### SQLite Database Initialization
On first startup, `src/api/main.py` runs `init_db()` automatically and creates `data/buildwise_projects.db` with `projects` and `history` tables. No manual database migration or seed command is needed.

---

## 6. Verification & Automated Test Suites

Run from repository root:
```powershell
# 1. Dataset integrity validation
.\.venv\Scripts\python.exe validate_data.py

# 2. ML inference smoke tests
.\.venv\Scripts\python.exe experiments\performance_prediction\inference.py

# 3. Backend unit & API acceptance test suite
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Run inside `frontend/`:
```powershell
cd frontend
npm run test
npm run build
npx playwright install chromium   # Only needed once per machine for browser E2E tests
npx playwright test
```

---

## 7. Common Windows Installation Errors & Fixes

- **PowerShell `running scripts is disabled on this system`:**
  Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in the current PowerShell window, then re-run `.venv\Scripts\Activate.ps1` or `.\scripts\setup_windows.ps1`.
- **`python` is not recognized or opens Microsoft Store:**
  Re-run the Python installer and enable **"Add python.exe to PATH"**, or use the Windows launcher `py -3.11 -m venv .venv`.
- **`npm ci` fails due to locked files or interrupted previous install:**
  Close any running Vite/Node processes, delete `frontend\node_modules`, and re-run `npm ci` inside `frontend/`.
- **Browser loads `{"detail":"Not Found"}` or blank page at `http://127.0.0.1:8000/`:**
  `frontend/dist/` has not been built yet. Run `cd frontend; npm run build` and restart Uvicorn.
- **Port `8000` already in use (`[Errno 10048]`):**
  Launch on another port: `.\scripts\start_windows.ps1 -Port 8080` or `.\.venv\Scripts\python.exe -m uvicorn src.api.main:app --host 127.0.0.1 --port 8080`.
- **`npx playwright test` reports missing browser executable:**
  Run `npx playwright install chromium` inside `frontend/` once to download the Playwright Chromium browser binary.
- **`scikit-learn` / `numpy` wheel build errors on Python 3.13+:**
  Use Python `3.10`, `3.11`, or `3.12` with binary wheels from `requirements.txt`.
