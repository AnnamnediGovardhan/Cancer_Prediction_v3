"""
Advanced Statistical Preprocessing Pipeline — v2
Improvements:
  - Mutual Information replaces ANOVA F-test (handles non-linear gene data)
  - Population gene means saved during fit (eliminates random fallback)
  - Cleaner transform path with consistent feature tracking
"""
import numpy as np
import pandas as pd
import joblib
import os
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.feature_selection import SelectKBest, mutual_info_classif, VarianceThreshold
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from scipy import stats

GENE_NAMES = [
    'TP53','BRCA1','BRCA2','EGFR','KRAS','PIK3CA','APC','PTEN','RB1','MYC',
    'VEGFA','CDH1','CDKN2A','ATM','SMAD4','VHL','MLH1','MSH2','BRAF','NRAS',
    'ERBB2','MET','ALK','RET','FGFR1','FGFR2','IDH1','IDH2','FLT3','KIT',
    'PDGFRA','ABL1','BCR','JAK2','STAT3','NF1','NF2','TSC1','TSC2','STK11',
    'KEAP1','NFE2L2','CTNNB1','AXIN1','FBXW7','NOTCH1','JAK1','DNMT3A','TET2','ASXL1'
]
CLINICAL_FEATURES = ['Age', 'BMI', 'BloodPressure', 'GlucoseLevel']
N_TOP_FEATURES = 6   # Matches qubit count


def load_and_clean_data(csv_path: str) -> tuple:
    """Load TCGA CSV and perform initial cleaning + encoding."""
    df = pd.read_csv(csv_path)

    df['Gender_enc']        = (df['Gender'] == 'Female').astype(float)
    df['SmokingHistory_enc']= df['SmokingHistory'].map({'Never': 0.0, 'Former': 0.5, 'Current': 1.0}).fillna(0.0)
    df['FamilyHistory_enc'] = (df['FamilyHistory'] == 'Yes').astype(float)
    df['TumorStage_enc']    = df['TumorStage'].map(
        {'Stage I': 0.25, 'Stage II': 0.5, 'Stage III': 0.75, 'Stage IV': 1.0}
    ).fillna(0.25)

    feature_cols = GENE_NAMES + CLINICAL_FEATURES + [
        'Gender_enc', 'SmokingHistory_enc', 'FamilyHistory_enc', 'TumorStage_enc'
    ]
    X = df[feature_cols].values.astype(float)
    y = df['Label'].values.astype(int)
    meta = df[['PatientID', 'PatientName', 'Age', 'Gender', 'CancerType',
               'CancerName', 'TumorStage', 'SurvivalStatus', 'Label']].copy()
    return X, y, feature_cols, meta


def remove_outliers_zscore(X: np.ndarray, y: np.ndarray, threshold: float = 3.5) -> tuple:
    """Remove samples where any feature Z-score exceeds threshold."""
    z = np.abs(stats.zscore(X, axis=0))
    mask = (z < threshold).all(axis=1)
    return X[mask], y[mask]


class QuantumPreprocessor:
    """
    Full preprocessing pipeline → N_TOP_FEATURES scaled to [0, π].

    Key upgrades vs v1:
      - mutual_info_classif instead of f_classif (non-linear gene relationships)
      - Stores population gene means for deterministic API fallback
      - n_gene_features tracked for safe feature-vector construction
    """

    def __init__(self, n_features: int = N_TOP_FEATURES):
        self.n_features     = n_features
        self.imputer        = SimpleImputer(strategy='median')
        self.var_selector   = VarianceThreshold(threshold=0.01)
        # FIX: mutual_info_classif handles non-linear dependencies in gene data
        self.kbest          = SelectKBest(mutual_info_classif, k=20)
        self.pca            = PCA(n_components=n_features, random_state=42)
        self.std_scaler     = StandardScaler()
        self.minmax         = MinMaxScaler(feature_range=(0, np.pi))
        self._fitted        = False
        # Population means for gene fallback (set during fit)
        self.gene_population_means: np.ndarray = None
        self.n_gene_features: int = len(GENE_NAMES)

    # ── Fit ───────────────────────────────────────────────────────────────
    def fit_transform(self, X: np.ndarray, y: np.ndarray) -> np.ndarray:
        # Save raw gene means BEFORE any transformation (first 50 cols are genes)
        self.gene_population_means = np.nanmean(X[:, :self.n_gene_features], axis=0)

        X = self.imputer.fit_transform(X)
        X = self.var_selector.fit_transform(X)
        X = self._correlation_filter_fit(X)

        k = min(20, X.shape[1])
        self.kbest.set_params(k=k)
        X = self.kbest.fit_transform(X, y)

        X = self.std_scaler.fit_transform(X)

        n_comp = min(self.n_features, X.shape[1])
        self.pca.set_params(n_components=n_comp)
        X = self.pca.fit_transform(X)

        X = self.minmax.fit_transform(X)
        self._fitted = True
        return X

    # ── Transform ────────────────────────────────────────────────────────
    def transform(self, X: np.ndarray) -> np.ndarray:
        assert self._fitted, "Call fit_transform first."
        X = self.imputer.transform(X)
        X = self.var_selector.transform(X)
        X = self._correlation_filter_transform(X)
        X = self.kbest.transform(X)
        X = self.std_scaler.transform(X)
        X = self.pca.transform(X)
        X = self.minmax.transform(X)
        return X

    # ── Correlation filter ────────────────────────────────────────────────
    def _correlation_filter_fit(self, X: np.ndarray, threshold: float = 0.95) -> np.ndarray:
        corr  = np.corrcoef(X.T)
        upper = np.triu(np.abs(corr), k=1)
        drop  = set()
        for i in range(upper.shape[0]):
            for j in range(i + 1, upper.shape[1]):
                if upper[i, j] > threshold:
                    drop.add(j)
        self._corr_keep = [i for i in range(X.shape[1]) if i not in drop]
        return X[:, self._corr_keep]

    def _correlation_filter_transform(self, X: np.ndarray) -> np.ndarray:
        return X[:, self._corr_keep]

    # ── Persistence ───────────────────────────────────────────────────────
    def save(self, path: str):
        joblib.dump(self, path)
        print(f"Preprocessor saved → {path}")

    @staticmethod
    def load(path: str) -> 'QuantumPreprocessor':
        return joblib.load(path)


def prepare_angle_encoded_features(X_scaled: np.ndarray) -> np.ndarray:
    """Clip to [0, π] — defensive guard after MinMaxScaler."""
    return np.clip(X_scaled, 0, np.pi)
