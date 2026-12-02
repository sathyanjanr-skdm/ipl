"""Shared model code. Files starting with '_' are not exposed as Vercel endpoints."""
import json
import os

import numpy as np

MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "model")

with open(os.path.join(MODEL_DIR, "preprocessing.json")) as f:
    PRE = json.load(f)

FEATURES = PRE["features"]
MEAN = np.array(PRE["mean"], dtype=np.float32)
SCALE = np.array(PRE["scale"], dtype=np.float32)

# value (lower-cased) -> (index, original name), per feature. Index == LabelEncoder code.
LOOKUP = {
    feat: {name.lower().strip(): (i, name) for i, name in enumerate(PRE["classes"][feat])}
    for feat in FEATURES
}

_weights_path = os.path.join(MODEL_DIR, "weights.npz")
if not os.path.exists(_weights_path):
    raise RuntimeError("model/weights.npz is missing. Run `python convert_model.py` first.")
_w = np.load(_weights_path)
LAYERS = [(_w[f"w{i}"], _w[f"b{i}"]) for i in range(int(_w["n_layers"]))]


def predict(payload):
    """Returns (result, errors). Exactly one of them is None."""
    errors = {}
    codes = []
    names = {}
    for feat in FEATURES:
        raw = str(payload.get(feat, "")).lower().strip()
        hit = LOOKUP[feat].get(raw)
        if hit is None:
            errors[feat] = "Choose a value from the list."
        else:
            codes.append(hit[0])
            names[feat] = hit[1]

    if not errors and names["bat_team"] == names["bowl_team"]:
        errors["bowl_team"] = "Batting and bowling teams must be different."

    if errors:
        return None, errors

    x = (np.array([codes], dtype=np.float32) - MEAN) / SCALE
    for i, (w, b) in enumerate(LAYERS):
        x = x @ w + b
        if i < len(LAYERS) - 1:
            x = np.maximum(x, 0)  # ReLU; Dropout is inactive at inference

    return {"score": max(0, int(round(float(x[0][0])))), "inputs": names}, None


def send_json(handler, status, body, cache=None):
    data = json.dumps(body).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(data)))
    if cache:
        handler.send_header("Cache-Control", cache)
    handler.end_headers()
    handler.wfile.write(data)
