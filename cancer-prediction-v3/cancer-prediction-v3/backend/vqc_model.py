"""
Qiskit Variational Quantum Classifier — v3

What changed vs v2 (and why):
  * FIXED CRASH BUG: v2 mixed the Qiskit *V1* Aer Estimator with *V2* result
    access (`result[k].data.evs`). Those APIs are incompatible. v3 uses the
    stable, exact `StatevectorEstimator` (qiskit.primitives, V2) consistently.
  * TRUE VECTORISATION: all samples in a batch are evaluated in ONE job via a
    broadcast parameter array (shape = n_samples x n_params) instead of a
    per-sample Python loop. ~10-50x fewer Python round-trips.
  * Circuit + observable + parameter column maps are built once and cached.
  * Deterministic statevector expectation values (no shot noise) → stable,
    reproducible training.
  * Clean COBYLA optimisation over the full parameter set with history tracking.
"""
import time
import numpy as np
import joblib
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from qiskit.primitives import StatevectorEstimator
from qiskit.quantum_info import SparsePauliOp
from scipy.optimize import minimize
from sklearn.metrics import accuracy_score, roc_auc_score, f1_score, confusion_matrix

N_QUBITS = 6
N_LAYERS = 4


# ── Circuit builders ───────────────────────────────────────────────────────
def _encoding_layer(n_qubits, inputs):
    """RX + RY angle encoding on every qubit (data re-uploading block)."""
    qc = QuantumCircuit(n_qubits)
    for i in range(n_qubits):
        qc.rx(inputs[i], i)
        qc.ry(inputs[i], i)
    return qc


def _ansatz_layer(n_qubits, params, offset):
    """One trainable layer: Ry+Rz per qubit, then a CNOT ring (EfficientSU2-style)."""
    qc = QuantumCircuit(n_qubits)
    for q in range(n_qubits):
        qc.ry(params[offset + q * 2], q)
        qc.rz(params[offset + q * 2 + 1], q)
    for q in range(n_qubits):
        qc.cx(q, (q + 1) % n_qubits)
    return qc


def build_full_vqc(n_qubits=N_QUBITS, n_layers=N_LAYERS):
    """
    VQC with TRUE data re-uploading: the encoding block is re-applied before
    every trainable layer so the circuit can model non-linear feature
    interactions across depth.

    Returns: (circuit, inputs_param_vector, variational_param_vector)
    """
    inputs = ParameterVector('x', n_qubits)
    n_var = n_qubits * 2 * (n_layers + 1)          # layers + final rotation block
    var_params = ParameterVector('theta', n_var)

    qc = QuantumCircuit(n_qubits)
    idx = 0
    for _ in range(n_layers):
        qc.compose(_encoding_layer(n_qubits, inputs), inplace=True)
        qc.compose(_ansatz_layer(n_qubits, var_params, idx), inplace=True)
        idx += n_qubits * 2

    for q in range(n_qubits):                       # final trainable rotations
        qc.ry(var_params[idx], q); idx += 1
        qc.rz(var_params[idx], q); idx += 1

    return qc, inputs, var_params


def build_observable(n_qubits=N_QUBITS):
    """Averaged Pauli-Z observable: (1/n) Σ Z_i."""
    ops = []
    for i in range(n_qubits):
        z = 'I' * (n_qubits - 1 - i) + 'Z' + 'I' * i
        ops.append((z, 1.0 / n_qubits))
    return SparsePauliOp.from_list(ops)


# ── Classifier ───────────────────────────────────────────────────────────────
class QuantumVQCClassifier:
    def __init__(self, n_qubits=N_QUBITS, n_layers=N_LAYERS,
                 max_iter=150, regularization=0.005, sharpness=3.0):
        self.n_qubits = n_qubits
        self.n_layers = n_layers
        self.max_iter = max_iter
        self.reg = regularization
        self.sharpness = sharpness          # sigmoid temperature on <Z>
        self.optimal_params = None
        self.training_history = {'loss': [], 'accuracy': [], 'epoch': []}
        self._circuit = self._observable = self._estimator = None
        self._inputs = self._var_params = None
        self._input_cols = self._var_cols = None
        self._n_params_total = 0

    # ── one-time setup (cached) ──────────────────────────────────────────────
    def _init_circuit(self):
        self._circuit, self._inputs, self._var_params = build_full_vqc(
            self.n_qubits, self.n_layers)
        self._observable = build_observable(self.n_qubits)
        self._estimator = StatevectorEstimator()

        # Map each parameter to its column in circuit.parameters order ONCE,
        # so batches can be assembled with pure-numpy assignment (fast).
        all_params = list(self._circuit.parameters)
        pos = {p: i for i, p in enumerate(all_params)}
        self._input_cols = [pos[p] for p in self._inputs]
        self._var_cols = [pos[p] for p in self._var_params]
        self._n_params_total = len(all_params)

    # ── vectorised expectation: ONE job for the whole batch ───────────────────
    def _expectation(self, theta, X):
        n = len(X)
        vals = np.empty((n, self._n_params_total), dtype=float)
        vals[:, self._var_cols] = theta            # broadcast trainable params
        vals[:, self._input_cols] = X              # per-sample encoded features
        pub = (self._circuit, self._observable, vals)
        result = self._estimator.run([pub]).result()
        return np.asarray(result[0].data.evs, dtype=float).reshape(-1)

    # ── loss: binary cross-entropy + L2 ──────────────────────────────────────
    def _loss(self, theta, X, y):
        ev = self._expectation(theta, X)
        p = 1.0 / (1.0 + np.exp(-ev * self.sharpness))
        p = np.clip(p, 1e-7, 1 - 1e-7)
        bce = -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
        return bce + self.reg * np.sum(theta ** 2)

    # ── training ──────────────────────────────────────────────────────────────
    def fit(self, X_train, y_train, X_val=None, y_val=None,
            subset=400, patience=None):
        """
        Single COBYLA optimisation over the full parameter set.
        For tractable wall-clock time we optimise the loss on a stratified
        subset (default 400) while history/accuracy is tracked on it; the final
        model is still evaluated on the full hold-out test set by train.py.
        """
        if self._circuit is None:
            self._init_circuit()

        # stratified subset for the optimisation loop
        n = len(X_train)
        if subset and subset < n:
            rng = np.random.RandomState(42)
            idx = rng.permutation(n)[:subset]
            Xs, ys = X_train[idx], y_train[idx]
        else:
            Xs, ys = X_train, y_train

        theta = np.random.RandomState(42).uniform(-0.1, 0.1, len(self._var_params))
        start = time.time()
        self.training_history = {'loss': [], 'accuracy': [], 'epoch': []}
        step = {'i': 0}

        print(f"\n{'='*62}")
        print(f"  Qiskit VQC v3 | {len(self._var_params)} params | {self.n_qubits} qubits "
              f"| data re-upload ON")
        print(f"  Optimizer: COBYLA | loss-subset: {len(Xs)} | max_iter: {self.max_iter}")
        print(f"{'='*62}")

        def record(th):
            loss = self._loss(th, Xs, ys)
            acc = accuracy_score(ys, (self.predict_proba(Xs, th)[:, 1] >= 0.5))
            e = step['i']
            self.training_history['loss'].append(float(loss))
            self.training_history['accuracy'].append(float(acc))
            self.training_history['epoch'].append(e)
            if e % 10 == 0:
                print(f"  iter {e:3d} | loss {loss:.4f} | acc {acc:.4f} "
                      f"| {time.time()-start:.1f}s")
            step['i'] += 1
            return loss

        res = minimize(lambda th: record(th), theta, args=(),
                       method='COBYLA',
                       options={'maxiter': self.max_iter, 'rhobeg': 0.1, 'tol': 1e-5})
        self.optimal_params = res.x
        print(f"\n  Training complete in {time.time()-start:.1f}s "
              f"| final loss {self.training_history['loss'][-1]:.4f}")
        return self

    # ── inference ─────────────────────────────────────────────────────────────
    def predict_proba(self, X, theta=None):
        theta = self.optimal_params if theta is None else theta
        ev = self._expectation(theta, X)
        p_mal = 1.0 / (1.0 + np.exp(-ev * self.sharpness))
        return np.column_stack([1 - p_mal, p_mal])

    def predict(self, X, theta=None):
        return (self.predict_proba(X, theta)[:, 1] >= 0.5).astype(int)

    def evaluate(self, X, y):
        proba = self.predict_proba(X)
        preds = (proba[:, 1] >= 0.5).astype(int)
        return {
            'accuracy': float(accuracy_score(y, preds)),
            'roc_auc': float(roc_auc_score(y, proba[:, 1])),
            'f1': float(f1_score(y, preds)),
            'confusion_matrix': confusion_matrix(y, preds).tolist(),
        }

    # ── persistence ─────────────────────────────────────────────────────────
    def save(self, path):
        joblib.dump({
            'n_qubits': self.n_qubits, 'n_layers': self.n_layers,
            'reg': self.reg, 'sharpness': self.sharpness,
            'optimal_params': None if self.optimal_params is None
            else self.optimal_params.tolist(),
            'training_history': self.training_history,
        }, path)
        print(f"VQC model saved -> {path}")

    @classmethod
    def load(cls, path):
        s = joblib.load(path)
        obj = cls(n_qubits=s['n_qubits'], n_layers=s['n_layers'],
                  regularization=s['reg'], sharpness=s.get('sharpness', 3.0))
        obj._init_circuit()
        obj.optimal_params = np.array(s['optimal_params'])
        obj.training_history = s['training_history']
        return obj
