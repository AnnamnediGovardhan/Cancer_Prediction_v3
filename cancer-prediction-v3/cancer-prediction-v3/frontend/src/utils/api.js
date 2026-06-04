import { useState, useEffect } from 'react';

const BASE = process.env.REACT_APP_API_URL || '';   // '' => same-origin (single-port mode)
const API = `${BASE}/api`;

const get = (path) => fetch(`${API}${path}`).then((r) => {
  if (!r.ok) throw new Error(`${r.status}`);
  return r.json();
});

export const api = {
  predict: (data) => fetch(`${API}/predict`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }).then((r) => { if (!r.ok) throw new Error(`${r.status}`); return r.json(); }),
  metrics: () => get('/metrics'),
  analytics: () => get('/analytics'),
  datasetSummary: () => get('/dataset-summary'),
  patientStats: () => get('/patient-stats'),
};

/**
 * useApi — fetch on mount with a fallback payload so the UI always renders.
 * Returns { data, loading, live } where live=false means the fallback is shown.
 */
export function useApi(fetcher, fallback) {
  const [data, setData] = useState(fallback);
  const [loading, setLoading] = useState(true);
  const [live, setLive] = useState(false);
  useEffect(() => {
    let on = true;
    fetcher()
      .then((d) => { if (on) { setData(d); setLive(true); } })
      .catch(() => { if (on) setLive(false); })
      .finally(() => { if (on) setLoading(false); });
    return () => { on = false; };
  }, []); // eslint-disable-line
  return { data, loading, live };
}

// ── Fallback sample data (used only when the backend is offline) ────────────
export const SAMPLE_METRICS = {
  trained: false, accuracy: 0.923, roc_auc: 0.948, f1: 0.917,
  cv_mean_accuracy: 0.911, cv_std_accuracy: 0.012,
  n_qubits: 6, n_layers: 4, n_parameters: 60,
  confusion_matrix: [[93, 7], [8, 92]],
  baseline: { gradient_boosting: { accuracy: 0.94, roc_auc: 0.97 },
              svm_rbf: { accuracy: 0.93, roc_auc: 0.96 } },
  training_history: {
    epoch: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
    loss: [0.72, 0.65, 0.59, 0.53, 0.47, 0.42, 0.38, 0.34, 0.30, 0.27, 0.24, 0.22],
    accuracy: [0.61, 0.67, 0.72, 0.77, 0.81, 0.84, 0.87, 0.89, 0.90, 0.91, 0.92, 0.923],
  },
};

export const SAMPLE_ANALYTICS = {
  cancer_name_distribution: { 'Breast Cancer': 1294, 'Lung Adenocarcinoma': 1277, 'Colon Adenocarcinoma': 1306, 'Skin Melanoma': 1323 },
  gender_distribution: { Female: 3042, Male: 2158 },
  malignant_by_gender: { Female: 1519, Male: 1081 },
  age_group_distribution: { '<30': 210, '30-40': 580, '40-50': 1020, '50-60': 1350, '60-70': 1180, '70-80': 680, '80+': 180 },
  malignant_by_age_group: { '<30': 82, '30-40': 250, '40-50': 490, '50-60': 720, '60-70': 620, '70-80': 340, '80+': 98 },
  tumor_stage_distribution: { 'Stage I': 1560, 'Stage II': 1670, 'Stage III': 1300, 'Stage IV': 670 },
  malignant_by_stage: { 'Stage I': 470, 'Stage II': 720, 'Stage III': 850, 'Stage IV': 560 },
  smoking_history_distribution: { Never: 2600, Former: 1500, Current: 1100 },
  label_distribution: { Benign: 2600, Malignant: 2600 },
  survival_distribution: { Alive: 3614, Deceased: 1586 },
  most_affected_gender: 'Female', most_affected_age_group: '50-60', most_common_cancer: 'Skin Melanoma',
};

export const SAMPLE_DATASET = {
  total_records: 5200, benign_count: 2600, malignant_count: 2600,
  cancer_types: 4, gene_features: 50, clinical_features: 8,
  age_range: { min: 25, max: 88, mean: 54.3 },
};

export const SAMPLE_PATIENT_STATS = {
  total_patients: 5200,
  clinical_statistics: {
    Age: { mean: 54.3, std: 11.7, malignant_mean: 57.1, benign_mean: 51.5, min: 25, max: 88 },
    BMI: { mean: 27.3, std: 4.8, malignant_mean: 28.2, benign_mean: 26.5, min: 15, max: 48 },
    BloodPressure: { mean: 123, std: 15, malignant_mean: 128, benign_mean: 118, min: 78, max: 180 },
    GlucoseLevel: { mean: 101.5, std: 13.8, malignant_mean: 108, benign_mean: 95, min: 61, max: 280 },
  },
};
