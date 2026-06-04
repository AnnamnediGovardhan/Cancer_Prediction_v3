# OncoVQC — Quantum Cancer Prediction Platform (v3)

A 6-qubit **Variational Quantum Classifier** (Qiskit) that predicts cancer
malignancy from TCGA gene-expression + clinical data, served through a FastAPI
backend and a clean React dashboard.

```
cancer-prediction-v3/
├── backend/           FastAPI app, VQC model, preprocessing, training
├── frontend/          React dashboard (clean, light, icon-driven UI)
├── data/              TCGA dataset (5,200 samples) + generator
├── models/            Trained artefacts + metrics.json (created by training)
├── analytics/         Matplotlib/seaborn report generator
├── notebooks/         Circuit exploration script
├── run.py             ⭐ single-terminal launcher
└── requirements.txt
```

---

## ▶️ Run it in a single terminal

You need **Python 3.10+** and **Node.js 18+** installed.

### One-time install
```bash
pip install -r requirements.txt        # Python deps
python run.py --install                # also installs frontend deps + runs
```

### Everyday use — pick ONE command

**Development (live reload, two ports, one terminal):**
```bash
python run.py
```
Then open **http://localhost:3000**. Backend runs on `:8000` (API docs at `/docs`).
Logs from both processes are interleaved and prefixed `[api]` / `[web]`.
Press **Ctrl+C** once to stop everything.

**Production (truly single process, single port):**
```bash
python run.py --prod
```
This builds the React app once and serves the whole stack from FastAPI.
Open **http://localhost:8000**.

> Windows users can double-run `start_windows.bat`; macOS/Linux `./start_unix.sh`.
> Both just call `run.py`.

The dashboard works immediately in **Demo Mode** (sample data). To get real
predictions and metrics, train the model first (next section).

---

## 🧠 Train the quantum model

```bash
python backend/train.py
```

This will:
1. Load & clean the TCGA dataset, remove outliers.
2. Fit the preprocessing pipeline (mutual-info selection → PCA → angle scaling).
3. Train a classical baseline (GradientBoosting + SVM) for comparison.
4. Run 5-fold cross-validation on the VQC.
5. Train the final VQC and write `models/vqc_model.pkl`, `preprocessor.pkl`,
   and real `models/metrics.json`.

Once trained, restart `run.py` — the sidebar flips to **Backend Online** and
all numbers become live.

---

## 🏗️ Architecture & what changed in v3

### Backend (key fixes)
- **Fixed a crash bug:** v2 mixed the Qiskit *V1* Aer Estimator with *V2* result
  access (`result[k].data.evs`). v3 uses the stable, exact
  `StatevectorEstimator` consistently.
- **Vectorised quantum execution:** every batch is evaluated in **one job** via
  a broadcast parameter array, instead of a per-sample Python loop.
- **Circuit + parameter column maps cached once** for fast repeated evaluation.
- **`/api/metrics`** returns `{"trained": false}` (200) before training instead
  of erroring, so the dashboard always renders.
- Analytics & patient-stats are computed straight from the CSV — useful with or
  without a trained model.
- Optionally serves the built frontend (single-port mode).

### Quantum model
- 6 qubits, 4 ansatz layers, **data re-uploading** before every layer.
- RX/RY angle encoding → EfficientSU2-style Ry+Rz + CNOT ring → averaged
  Pauli-Z measurement → sigmoid.
- COBYLA optimiser (gradient-free, stable on quantum loss landscapes).

### Frontend (redesigned)
- New **clean, light, clinical** theme — no glow, particles, or scan lines.
- Icon-driven sidebar and cards (lucide-react), soft shadows, Inter font.
- Shared UI kit (`components/ui.jsx`) keeps pages small and consistent.
- **All pages now fetch live data** from the backend with graceful fallback.

---

## 🔌 API reference

| Method | Endpoint               | Purpose                                  |
|--------|------------------------|------------------------------------------|
| POST   | `/api/predict`         | Predict malignancy for one patient       |
| GET    | `/api/metrics`         | VQC + baseline metrics (`trained` flag)  |
| GET    | `/api/analytics`       | Cohort distributions                     |
| GET    | `/api/patient-stats`   | Benign vs malignant biomarker stats      |
| GET    | `/api/dataset-summary` | Dataset shape & ranges                   |
| GET    | `/api/health`          | Health + model-trained flag              |

---

## 🧪 Notes
- The bundled TCGA dataset is **synthetic** and highly separable, so accuracy is
  very high; swap in real data via `data/generate_dataset.py` patterns.
- This is a research/education demo and **not** a medical device.
