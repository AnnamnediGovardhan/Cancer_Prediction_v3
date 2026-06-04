"""
FastAPI Backend — Cancer Prediction VQC v3

Improvements vs v2:
  * /metrics returns 200 with a {"trained": false} flag when the model has not
    been trained yet (instead of a scary 503) so the dashboard always renders.
  * Live analytics / patient-stats are computed straight from the CSV and need
    NO trained model — the dashboard is useful before training.
  * Optionally serves the built React app (frontend/build) as static files, so
    the whole stack can run as ONE process on ONE port.
  * Cancer type inferred from gene-expression signatures; gene fallback uses
    population means (both carried over and kept correct).
"""
import os, sys, json
from contextlib import asynccontextmanager
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Optional, List

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preprocessing import (QuantumPreprocessor, prepare_angle_encoded_features, GENE_NAMES)
from vqc_model import QuantumVQCClassifier

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA_PATH = os.path.join(ROOT, 'data', 'tcga_gene_expression_dataset.csv')
PREP_PATH = os.path.join(ROOT, 'models', 'preprocessor.pkl')
MODEL_PATH = os.path.join(ROOT, 'models', 'vqc_model.pkl')
METRICS_PATH = os.path.join(ROOT, 'models', 'metrics.json')
BUILD_DIR = os.path.join(ROOT, 'frontend', 'build')

ALLOWED_ORIGIN = os.getenv("CORS_ORIGIN", "http://localhost:3000")
_assets: dict = {}


def _load_assets():
    if os.path.exists(PREP_PATH):
        _assets['prep'] = QuantumPreprocessor.load(PREP_PATH)
    if os.path.exists(MODEL_PATH):
        _assets['vqc'] = QuantumVQCClassifier.load(MODEL_PATH)
    if os.path.exists(DATA_PATH):
        _assets['df'] = pd.read_csv(DATA_PATH)
    if os.path.exists(METRICS_PATH):
        try:
            with open(METRICS_PATH) as f:
                m = json.load(f)
            if m.get('accuracy') is not None:
                _assets['metrics'] = m
        except Exception:
            pass
    print("Model + assets loaded." if 'vqc' in _assets
          else "Dataset loaded. Model NOT trained — run: python backend/train.py")


@asynccontextmanager
async def lifespan(app: FastAPI):
    _load_assets()
    yield
    _assets.clear()


app = FastAPI(title="Cancer Prediction — Qiskit VQC v3",
              version="3.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ALLOWED_ORIGIN, "http://localhost:3000"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


class PatientInput(BaseModel):
    age: float = Field(50.0, ge=18, le=100)
    bmi: float = Field(25.0, ge=10, le=60)
    blood_pressure: float = Field(120.0, ge=50, le=200)
    glucose_level: float = Field(100.0, ge=50, le=300)
    gender: str = Field("Female")
    smoking_history: str = Field("Never")
    family_history: str = Field("No")
    tumor_stage: str = Field("Stage I")
    gene_values: Optional[List[float]] = None


CANCER_GENE_SIGNATURES = {
    'Breast Cancer':        ['BRCA1', 'BRCA2', 'ERBB2'],
    'Lung Adenocarcinoma':  ['EGFR', 'KRAS', 'ALK', 'RET'],
    'Colon Adenocarcinoma': ['APC', 'KRAS', 'SMAD4', 'MLH1'],
    'Skin Melanoma':        ['BRAF', 'NRAS', 'KIT', 'CDKN2A'],
}


def _infer_cancer_type(gene_values: np.ndarray) -> str:
    gidx = {g: i for i, g in enumerate(GENE_NAMES)}
    best, best_score = 'Breast Cancer', -np.inf
    for ctype, markers in CANCER_GENE_SIGNATURES.items():
        ids = [gidx[g] for g in markers if g in gidx]
        score = float(np.mean(gene_values[ids])) if ids else 0.0
        if score > best_score:
            best, best_score = ctype, score
    return best


def _build_feature_vector(p: PatientInput, prep: QuantumPreprocessor):
    gender = 1.0 if p.gender == 'Female' else 0.0
    smoke = {'Never': 0.0, 'Former': 0.5, 'Current': 1.0}.get(p.smoking_history, 0.0)
    fhist = 1.0 if p.family_history == 'Yes' else 0.0
    stage = {'Stage I': 0.25, 'Stage II': 0.5,
             'Stage III': 0.75, 'Stage IV': 1.0}.get(p.tumor_stage, 0.25)
    if p.gene_values and len(p.gene_values) == len(GENE_NAMES):
        genes = np.array(p.gene_values, dtype=float)
    else:
        genes = prep.gene_population_means.copy()
    clinical = np.array([p.age, p.bmi, p.blood_pressure, p.glucose_level,
                         gender, smoke, fhist, stage])
    return np.concatenate([genes, clinical]).reshape(1, -1), genes


@app.post("/api/predict")
async def predict(patient: PatientInput):
    vqc, prep = _assets.get('vqc'), _assets.get('prep')
    if vqc is None or prep is None:
        raise HTTPException(503, "Model not trained. Run: python backend/train.py")
    try:
        X_raw, genes = _build_feature_vector(patient, prep)
        Xq = prepare_angle_encoded_features(prep.transform(X_raw))
        proba = vqc.predict_proba(Xq)[0]
        pm = float(proba[1])
        label = int(pm >= 0.5)
        return {
            "prediction_label": label,
            "prediction": "Malignant" if label else "Benign",
            "cancer_probability": round(pm, 4),
            "confidence": round(float(max(proba)), 4),
            "predicted_cancer_type": _infer_cancer_type(genes),
            "risk_level": "High" if pm > 0.75 else "Medium" if pm > 0.45 else "Low",
        }
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/api/metrics")
async def metrics():
    m = _assets.get('metrics')
    if m is None:
        return {"trained": False,
                "message": "Run 'python backend/train.py' to generate real metrics."}
    return {"trained": True, **m}


@app.get("/api/analytics")
async def analytics():
    df = _assets.get('df')
    if df is None:
        raise HTTPException(503, "Dataset not found.")
    df = df.copy()
    bins = [0, 30, 40, 50, 60, 70, 80, 100]
    labels = ['<30', '30-40', '40-50', '50-60', '60-70', '70-80', '80+']
    df['AgeGroup'] = pd.cut(df['Age'], bins=bins, labels=labels)
    mal_gender = df[df['Label'] == 1]['Gender'].value_counts().to_dict()
    mal_age = df[df['Label'] == 1]['AgeGroup'].value_counts().sort_index().to_dict()
    label_dist = df['Label'].value_counts().to_dict()
    return {
        "cancer_type_distribution": df['CancerType'].value_counts().to_dict(),
        "cancer_name_distribution": df['CancerName'].value_counts().to_dict(),
        "gender_distribution": df['Gender'].value_counts().to_dict(),
        "malignant_by_gender": mal_gender,
        "age_group_distribution": {str(k): int(v) for k, v in
                                   df['AgeGroup'].value_counts().sort_index().items()},
        "malignant_by_age_group": {str(k): int(v) for k, v in mal_age.items()},
        "tumor_stage_distribution": df['TumorStage'].value_counts().to_dict(),
        "malignant_by_stage": df[df['Label'] == 1]['TumorStage'].value_counts().to_dict(),
        "smoking_history_distribution": df['SmokingHistory'].value_counts().to_dict(),
        "label_distribution": {"Benign": int(label_dist.get(0, 0)),
                               "Malignant": int(label_dist.get(1, 0))},
        "survival_distribution": df['SurvivalStatus'].value_counts().to_dict(),
        "most_affected_gender": max(mal_gender, key=mal_gender.get) if mal_gender else "N/A",
        "most_affected_age_group": max(mal_age, key=mal_age.get) if mal_age else "N/A",
        "most_common_cancer": df['CancerName'].value_counts().idxmax(),
    }


@app.get("/api/dataset-summary")
async def dataset_summary():
    df = _assets.get('df')
    if df is None:
        raise HTTPException(503, "Dataset not found.")
    return {
        "total_records": len(df),
        "benign_count": int((df['Label'] == 0).sum()),
        "malignant_count": int((df['Label'] == 1).sum()),
        "cancer_types": int(df['CancerType'].nunique()),
        "gene_features": 50, "clinical_features": 8, "total_features": 58,
        "age_range": {"min": int(df['Age'].min()), "max": int(df['Age'].max()),
                      "mean": round(float(df['Age'].mean()), 1)},
    }


@app.get("/api/patient-stats")
async def patient_stats():
    df = _assets.get('df')
    if df is None:
        raise HTTPException(503, "Dataset not found.")
    out = {}
    for col in ['Age', 'BMI', 'BloodPressure', 'GlucoseLevel']:
        out[col] = {
            "mean": round(float(df[col].mean()), 2),
            "std": round(float(df[col].std()), 2),
            "min": round(float(df[col].min()), 2),
            "max": round(float(df[col].max()), 2),
            "malignant_mean": round(float(df[df['Label'] == 1][col].mean()), 2),
            "benign_mean": round(float(df[df['Label'] == 0][col].mean()), 2),
        }
    return {"clinical_statistics": out, "total_patients": len(df)}


@app.get("/api/health")
async def health():
    return {"status": "ok", "model_trained": 'vqc' in _assets, "version": "3.0.0"}


# ── Serve built frontend (single-process / single-port mode) ─────────────────
if os.path.isdir(BUILD_DIR):
    app.mount("/static", StaticFiles(directory=os.path.join(BUILD_DIR, "static")),
              name="static")

    @app.get("/{full_path:path}")
    async def spa(full_path: str):
        target = os.path.join(BUILD_DIR, full_path)
        if full_path and os.path.isfile(target):
            return FileResponse(target)
        return FileResponse(os.path.join(BUILD_DIR, "index.html"))
