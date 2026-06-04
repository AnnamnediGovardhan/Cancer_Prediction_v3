"""
VQC Exploration Script — v3
Shows the upgraded circuit with true data re-uploading.
Run: python notebooks/vqc_exploration.py
"""
import numpy as np
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backend.vqc_model import build_full_vqc, build_observable, QuantumVQCClassifier
from qiskit.primitives import StatevectorEstimator

print("=" * 65)
print("  Qiskit VQC v3 — Circuit Exploration (Data Re-Uploading)")
print("=" * 65)

N_QUBITS, N_LAYERS = 6, 4
qc, inputs, var_params = build_full_vqc(N_QUBITS, N_LAYERS)
observable = build_observable(N_QUBITS)

print(f"\n[1] Full VQC Circuit (with data re-uploading):")
print(f"    Qubits         : {N_QUBITS}")
print(f"    Layers         : {N_LAYERS}")
print(f"    Variational Params: {len(var_params)}")
print(f"    Circuit Depth  : {qc.depth()}")
print(f"    Gate Count     : {qc.count_ops()}")
print(f"    Input Params   : {len(inputs)}  (re-used each layer)")

# Sample inference
print("\n[2] Sample Inference with Random Parameters...")
sample_x     = np.random.uniform(0, np.pi, N_QUBITS)
sample_theta = np.random.uniform(-0.5, 0.5, len(var_params))

param_dict = {}
for i, p in enumerate(inputs):
    param_dict[p] = float(sample_x[i])
for i, p in enumerate(var_params):
    param_dict[p] = float(sample_theta[i])

bound_qc = qc.assign_parameters(param_dict)
estimator = StatevectorEstimator()
job       = estimator.run([(bound_qc, observable)])
result    = job.result()
expval    = float(result[0].data.evs)
prob_mal  = 1.0 / (1.0 + np.exp(-expval * 3.0))

print(f"    Input features  : {np.round(sample_x, 3)}")
print(f"    ⟨Z⟩ expectation : {expval:.4f}")
print(f"    P(malignant)    : {prob_mal:.4f}")
print(f"    Prediction      : {'Malignant' if prob_mal >= 0.5 else 'Benign'}")

print("\n" + "=" * 65)
print("  v3 improvements active:")
print("  ✓ Data re-uploading before each ansatz layer")
print("  ✓ Vectorised StatevectorEstimator (exact, V2 API)")
print("  ✓ COBYLA optimizer")
print("  Run 'python backend/train.py' to train the full model.")
print("=" * 65)
