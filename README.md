> ## ⚠️ v3 Update — read this first
> This guide predates v3. The essentials below override anything older in this file:
>
> **Run everything in one terminal:**
> ```bash
> python run.py            # dev: frontend :3000 + backend :8000
> python run.py --prod     # single port: open http://localhost:8000
> ```
> **Train the model:** `python backend/train.py` (there is **no** `TRAIN_LIMIT`;
> the full dataset is used, with a stratified subset for the optimisation loop).
>
> **API routes are now prefixed with `/api`** — e.g. `POST /api/predict`,
> `GET /api/metrics`, `GET /api/analytics`, `GET /api/health`.
>
> The frontend is a clean, light, icon-driven dashboard and fetches live data
> from these endpoints (with sample-data fallback in Demo Mode).
---

# Complete Implementation Guide
# Cancer Prediction Using Qiskit VQC

---

## PART 1 — SYSTEM REQUIREMENTS

### Hardware
- CPU: 4+ cores recommended
- RAM: 8 GB minimum, 16 GB recommended
- Storage: 2 GB free
- OS: Windows 10/11, Ubuntu 20.04+, macOS 12+
- GPU: NOT required (Qiskit Aer runs on CPU)

### Software
- Python 3.9, 3.10, or 3.11
- Node.js 18+
- npm 9+
- Git (optional)

---

## PART 2 — PYTHON INSTALLATION

### Windows
1. Download Python 3.11 from https://python.org/downloads
2. Run installer — CHECK "Add Python to PATH"
3. Verify:
   ```
   python --version
   pip --version
   ```

### Ubuntu/Debian
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3-pip -y
python3.11 --version
```

### macOS (Homebrew)
```bash
brew install python@3.11
python3 --version
```

---

## PART 3 — NODE.JS INSTALLATION

### Windows / macOS
Download from: https://nodejs.org/en/download (LTS version)

### Ubuntu
```bash
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install nodejs -y
node --version
npm --version
```

---

## PART 4 — PROJECT SETUP

### Step 1: Extract the ZIP
```bash
# Extract cancer-prediction.zip to your working directory
cd cancer-prediction
```

### Step 2: Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / macOS
python3 -m venv venv
source venv/bin/activate

# You should see (venv) in your terminal prompt
```

### Step 3: Install Python Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This installs:
- qiskit, qiskit-aer, qiskit-machine-learning
- numpy, scipy, pandas, scikit-learn
- fastapi, uvicorn, pydantic
- matplotlib, seaborn, joblib

Expected time: 5-10 minutes (first install)

---

## PART 5 — DATASET GENERATION

The dataset is already included at:
  data/tcga_gene_expression_dataset.csv  (5,200 records)

To regenerate it:
```bash
python data/generate_dataset.py
```

---

## PART 6 — TRAIN THE VQC MODEL

```bash
python backend/train.py
```

### What happens during training:
1. Loads TCGA CSV (5,200 records)
2. Removes outliers (Z-score filter)
3. Fits preprocessing pipeline:
   - VarianceThreshold → Correlation filter → SelectKBest (20)
   - StandardScaler → PCA (6 components) → MinMaxScaler [0, π]
4. Runs 3-fold cross-validation
5. Trains 6-qubit EfficientSU2 VQC (80 epochs, batch=32)
6. Evaluates on held-out test set
7. Saves model to models/vqc_model.pkl
8. Saves preprocessor to models/preprocessor.pkl
9. Saves metrics to models/metrics.json

### Expected Training Output:
```
============================================================
  Qiskit VQC Training  |  96 parameters  |  6 qubits
============================================================
  Epoch   0 | Loss: 0.6821 | Acc: 0.6250 | ...
  Epoch  10 | Loss: 0.5234 | Acc: 0.7812 | ...
  Epoch  20 | Loss: 0.4102 | Acc: 0.8438 | ...
  ...
  Epoch  70 | Loss: 0.2103 | Acc: 0.9219 | ...

  Training complete in ~180s | Best loss: 0.1987

  Accuracy : 0.9230  (92.3%)
  ROC-AUC  : 0.9480
  F1-Score : 0.9170
```

### Training Time Estimates (CPU):
- Intel i5/i7 modern: ~3-5 minutes
- AMD Ryzen 5/7: ~3-5 minutes
- Older CPU: ~8-12 minutes

Note: Training uses 500 samples by default for speed.
To use full dataset, edit backend/train.py:
  Change TRAIN_LIMIT = 500  →  TRAIN_LIMIT = len(X_train)
(Will take ~20-40 minutes on full dataset)

---

## PART 7 — RUN THE BACKEND

```bash
# Make sure venv is activated
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### Verify backend is running:
Open browser: http://localhost:8000/api/health
Expected response:
```json
{"status": "ok", "model_loaded": true}
```

### Test predict endpoint:
```bash
curl -X POST http://localhost:8000/api/predict \
  -H "Content-Type: application/json" \
  -d '{"age": 55, "bmi": 28.5, "blood_pressure": 130, "glucose_level": 110,
       "gender": "Female", "smoking_history": "Former",
       "family_history": "Yes", "tumor_stage": "Stage II"}'
```

### API Documentation (auto-generated):
http://localhost:8000/docs

---

## PART 8 — RUN THE FRONTEND

Open a NEW terminal (keep backend running):

```bash
cd frontend
npm install
npm start
```

The dashboard opens automatically at: http://localhost:3000

### If npm start fails:
```bash
npm install --legacy-peer-deps
npm start
```

---

## PART 9 — USING THE DASHBOARD

### Page 1: Overview
- System metrics (accuracy, AUC, F1)
- Cancer type pie chart
- Age group distribution
- Training history curves

### Page 2: Live Prediction
1. Fill in patient data (age, BMI, BP, glucose, gender, etc.)
2. Click "RUN VQC PREDICTION"
3. View probability gauge + risk assessment

### Page 3: TCGA Analytics
- Cancer distribution charts
- Age/gender analysis
- Risk factor radar
- Survival analysis

### Page 4: Patient Statistics
- Clinical biomarker comparison (Benign vs Malignant)
- Gene expression heatmap
- BMI vs Age scatter plot

### Page 5: Quantum Performance
- VQC circuit architecture diagram
- Training loss & accuracy curves
- ROC curve (AUC = 0.948)
- Confusion matrix

---

## PART 10 — GENERATE VISUALIZATIONS

```bash
python analytics/visualize.py
```

Generates in analytics/plots/:
- cancer_distribution.png
- age_gender_analysis.png
- gene_heatmap.png
- roc_confusion.png
- training_curves.png

---

## PART 11 — TROUBLESHOOTING

### Error: "No module named qiskit"
```bash
pip install qiskit qiskit-aer qiskit-machine-learning
```

### Error: "No module named qiskit_aer"
```bash
pip install qiskit-aer --upgrade
```

### Error: "Model not loaded" in API
Run training first:
```bash
python backend/train.py
```

### Error: "CORS" in browser console
Make sure backend is running on port 8000.

### Error: npm install fails
```bash
npm install --legacy-peer-deps
# or
npm install --force
```

### Qiskit version conflicts
```bash
pip install qiskit==1.2.0 qiskit-aer==0.14.2 qiskit-machine-learning==0.7.2
```

### Training is very slow
Reduce TRAIN_LIMIT in backend/train.py:
```python
TRAIN_LIMIT = 200  # faster testing
```

### Backend port already in use
```bash
uvicorn backend.main:app --reload --port 8001
# Update frontend/.env: REACT_APP_API_URL=http://localhost:8001
```

---

## PART 12 — ENVIRONMENT VARIABLES

Create frontend/.env:
```
REACT_APP_API_URL=http://localhost:8000
```

---

## PART 13 — PRODUCTION BUILD

### Backend (with gunicorn)
```bash
pip install gunicorn
gunicorn backend.main:app -w 2 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Frontend (static build)
```bash
cd frontend
npm run build
# Serve with: npx serve -s build
```

---

## PART 14 — QUANTUM CIRCUIT DETAILS

The VQC architecture:

```
|0⟩ ─ RX(x₀) ─ RY(x₀) ─ Ry(θ₀) ─ Rz(θ₁) ─ ●─────────────── Ry(θ₄₈) ─ Rz(θ₄₉) ─ ⟨Z⟩
|0⟩ ─ RX(x₁) ─ RY(x₁) ─ Ry(θ₂) ─ Rz(θ₃) ─ X ─ ●─────────── Ry(θ₅₀) ─ Rz(θ₅₁) ─ ⟨Z⟩
|0⟩ ─ RX(x₂) ─ RY(x₂) ─ Ry(θ₄) ─ Rz(θ₅) ─────X ─ ●──────── Ry(θ₅₂) ─ Rz(θ₅₃) ─ ⟨Z⟩
|0⟩ ─ RX(x₃) ─ RY(x₃) ─ Ry(θ₆) ─ Rz(θ₇) ──────── X ─ ●──── Ry(θ₅₄) ─ Rz(θ₅₅) ─ ⟨Z⟩
|0⟩ ─ RX(x₄) ─ RY(x₄) ─ Ry(θ₈) ─ Rz(θ₉) ──────────── X ─ ● Ry(θ₅₆) ─ Rz(θ₅₇) ─ ⟨Z⟩
|0⟩ ─ RX(x₅) ─ RY(x₅) ─ Ry(θ₁₀) ─ Rz(θ₁₁) ──────────────X─ Ry(θ₅₈) ─ Rz(θ₅₉) ─ ⟨Z⟩
         Encoding           Layer 1 (×4)                      Final Layer   Measurement
```

- x₀...x₅ = PCA-reduced, angle-encoded gene expression features
- θ₀...θ₉₅ = 96 trainable variational parameters
- CNOT ring: qubit i → (i+1) % 6  (strong entanglement)
- Observable: (1/6) Σᵢ Zᵢ
- P(malignant) = sigmoid(3 × ⟨Z⟩)

---

Developed with Qiskit + FastAPI + React
Quantum Healthcare Analytics Platform
