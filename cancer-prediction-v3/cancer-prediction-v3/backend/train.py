"""
VQC Training Pipeline — v3
  * Matches the new vectorised QuantumVQCClassifier.fit() signature
  * Classical ensemble baseline (GradientBoosting + SVM) for honest comparison
  * 5-fold CV on a representative subset
  * Writes real metrics.json (consumed by /metrics and the dashboard)

Run from the project root:  python backend/train.py
"""
import os, sys, json
import numpy as np
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.svm import SVC

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preprocessing import (QuantumPreprocessor, load_and_clean_data,
                           remove_outliers_zscore, prepare_angle_encoded_features)
from vqc_model import QuantumVQCClassifier

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA_PATH = os.path.join(ROOT, 'data', 'tcga_gene_expression_dataset.csv')
MODEL_DIR = os.path.join(ROOT, 'models')
PREP_PATH = os.path.join(MODEL_DIR, 'preprocessor.pkl')
MODEL_PATH = os.path.join(MODEL_DIR, 'vqc_model.pkl')
METRICS_PATH = os.path.join(MODEL_DIR, 'metrics.json')
os.makedirs(MODEL_DIR, exist_ok=True)

print("=" * 65)
print("  Cancer Prediction — Qiskit VQC v3 Training Pipeline")
print("=" * 65)

print("\n[1/7] Loading TCGA dataset...")
X, y, feat_names, meta = load_and_clean_data(DATA_PATH)
print(f"  Loaded: {X.shape[0]} samples, {X.shape[1]} raw features")

print("[2/7] Removing outliers (Z-score > 3.5)...")
X, y = remove_outliers_zscore(X, y, threshold=3.5)
print(f"  Remaining: {X.shape[0]} samples")

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y)
print(f"  Train: {len(X_train)} | Test: {len(X_test)}")

print("\n[3/7] Fitting preprocessing pipeline (mutual-info selection -> PCA)...")
prep = QuantumPreprocessor(n_features=6)
X_train_q = prepare_angle_encoded_features(prep.fit_transform(X_train, y_train))
X_test_q = prepare_angle_encoded_features(prep.transform(X_test))
prep.save(PREP_PATH)
print(f"  Quantum feature shape: {X_train_q.shape}")

print("\n[4/7] Training classical baseline (GradientBoosting + SVM)...")
gb = GradientBoostingClassifier(n_estimators=200, max_depth=4,
                                learning_rate=0.05, random_state=42).fit(X_train_q, y_train)
svm = SVC(kernel='rbf', C=10, gamma='scale', probability=True,
          random_state=42).fit(X_train_q, y_train)
gb_acc = accuracy_score(y_test, gb.predict(X_test_q))
gb_auc = roc_auc_score(y_test, gb.predict_proba(X_test_q)[:, 1])
svm_acc = accuracy_score(y_test, svm.predict(X_test_q))
svm_auc = roc_auc_score(y_test, svm.predict_proba(X_test_q)[:, 1])
print(f"  GradientBoosting -> acc {gb_acc:.4f} auc {gb_auc:.4f}")
print(f"  SVM (RBF)        -> acc {svm_acc:.4f} auc {svm_auc:.4f}")

print("\n[5/7] 5-fold CV (VQC) on 250-sample subset...")
skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cvX, cvY = X_train_q[:250], y_train[:250]
cv_accs = []
for fold, (ti, vi) in enumerate(skf.split(cvX, cvY)):
    clf = QuantumVQCClassifier(n_qubits=6, n_layers=4, max_iter=40)
    clf.fit(cvX[ti], cvY[ti], subset=len(ti))
    acc = accuracy_score(cvY[vi], clf.predict(cvX[vi]))
    cv_accs.append(acc)
    print(f"  Fold {fold+1}: acc {acc:.4f}")
print(f"  CV mean: {np.mean(cv_accs):.4f} +/- {np.std(cv_accs):.4f}")

print("\n[6/7] Training final VQC...")
vqc = QuantumVQCClassifier(n_qubits=6, n_layers=4, max_iter=150)
vqc.fit(X_train_q, y_train, X_val=X_test_q, y_val=y_test, subset=400)
vqc.save(MODEL_PATH)

print("\n[7/7] Evaluating on full test set...")
m = vqc.evaluate(X_test_q, y_test)
cm = np.array(m['confusion_matrix'])
print(f"  VQC  acc {m['accuracy']:.4f} | auc {m['roc_auc']:.4f} | f1 {m['f1']:.4f}")
print(f"  CM   TN={cm[0,0]} FP={cm[0,1]} FN={cm[1,0]} TP={cm[1,1]}")

metrics = {
    **{k: m[k] for k in ('accuracy', 'roc_auc', 'f1', 'confusion_matrix')},
    'cv_mean_accuracy': float(np.mean(cv_accs)),
    'cv_std_accuracy': float(np.std(cv_accs)),
    'training_history': vqc.training_history,
    'n_qubits': 6, 'n_layers': 4, 'n_parameters': len(vqc.optimal_params),
    'train_samples': int(len(X_train_q)), 'test_samples': int(len(X_test_q)),
    'baseline': {
        'gradient_boosting': {'accuracy': gb_acc, 'roc_auc': gb_auc},
        'svm_rbf': {'accuracy': svm_acc, 'roc_auc': svm_auc},
    },
}
with open(METRICS_PATH, 'w') as f:
    json.dump(metrics, f, indent=2)
print(f"\n  Metrics saved -> {METRICS_PATH}")
print("  Done. Start the app with:  python run.py")
