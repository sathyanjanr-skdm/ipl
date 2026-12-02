"""
Run this ONCE on your own machine (or in Colab) before deploying.

It converts your trained artifacts into small files the Vercel backend can load
with only NumPy (no TensorFlow, which is too big for Vercel's 250 MB limit):

    source_artifacts/ipl_model.keras  ->  model/weights.npz
    source_artifacts/encoders.pkl     ->  model/preprocessing.json
    source_artifacts/scaler.pkl       ->  model/preprocessing.json

Usage:
    pip install tensorflow numpy
    python convert_model.py
"""
import json
import pickle
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")

ROOT = Path(__file__).parent
SRC = ROOT / "source_artifacts"
OUT = ROOT / "model"
OUT.mkdir(exist_ok=True)

FEATURES = ["bat_team", "bowl_team", "batsman", "bowler", "venue"]  # order used in training

# ---- preprocessing -------------------------------------------------------
# preprocessing.json is already included in the project. Only if it is missing do we
# fall back to reading the pickles (which needs a working scikit-learn).
pre_path = OUT / "preprocessing.json"
if pre_path.exists():
    with open(pre_path) as f:
        pre = json.load(f)
    print("Using existing model/preprocessing.json")
else:
    with open(SRC / "encoders.pkl", "rb") as f:
        encoders = pickle.load(f)
    with open(SRC / "scaler.pkl", "rb") as f:
        scaler = pickle.load(f)
    pre = {
        "features": FEATURES,
        "classes": {k: [str(c) for c in encoders[k].classes_] for k in FEATURES},
        "mean": [float(x) for x in scaler.mean_],
        "scale": [float(x) for x in scaler.scale_],
    }
    with open(pre_path, "w") as f:
        json.dump(pre, f)
    print("Wrote model/preprocessing.json")

# ---- model weights -------------------------------------------------------
from tensorflow.keras.models import load_model  # noqa: E402

model = load_model(SRC / "ipl_model.keras")
dense = [l for l in model.layers if l.__class__.__name__ == "Dense"]
arrays = {"n_layers": np.array(len(dense))}
for i, layer in enumerate(dense):
    w, b = layer.get_weights()
    arrays[f"w{i}"] = w.astype(np.float32)
    arrays[f"b{i}"] = b.astype(np.float32)
np.savez_compressed(OUT / "weights.npz", **arrays)
print(f"Wrote model/weights.npz ({len(dense)} dense layers)")

# ---- sanity check: NumPy forward pass must match Keras --------------------
rng = np.random.default_rng(0)
sample = np.column_stack(
    [rng.integers(0, len(pre["classes"][k]), size=20) for k in FEATURES]
).astype(float)
scaled = (sample - np.array(pre["mean"])) / np.array(pre["scale"])

x = scaled.astype(np.float32)
for i in range(len(dense)):
    x = x @ arrays[f"w{i}"] + arrays[f"b{i}"]
    if i < len(dense) - 1:
        x = np.maximum(x, 0)

keras_out = model.predict(scaled, verbose=0).ravel()
diff = float(np.max(np.abs(keras_out - x.ravel())))
print(f"Max difference vs Keras on 20 random rows: {diff:.6f}")
assert diff < 1e-2, "NumPy output does not match Keras. Do not deploy."
print("OK - ready to deploy.")
