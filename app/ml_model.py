# app/ml_model.py
import os
from typing import Optional, Dict, List

import numpy as np
import onnxruntime as ort

# Default path, can be overridden with env var FETAL_RISK_MODEL_PATH
MODEL_PATH = os.getenv("FETAL_RISK_MODEL_PATH", "/app/models/fetal_risk.onnx")

_session: Optional[ort.InferenceSession] = None
_input_name: Optional[str] = None
_output_name: Optional[str] = None


def _load_model() -> Optional[ort.InferenceSession]:
    global _session, _input_name, _output_name

    if _session is not None:
        return _session

    if not os.path.exists(MODEL_PATH):
        # No model file yet – caller will fall back to rule-based logic
        return None

    _session = ort.InferenceSession(
        MODEL_PATH,
        providers=["CPUExecutionProvider"],
    )
    _input_name = _session.get_inputs()[0].name
    _output_name = _session.get_outputs()[0].name
    return _session


def predict_risk_from_features(features: List[float]) -> Optional[Dict]:
    """
    Run ONNX model on a simple feature vector.

    Assumes:
      - model has a single float32 input of shape [1, N]
      - output is a single float32 or [1, 1] giving "probability of high risk"
        (you can adapt this once you know your model's output shape).
    """
    sess = _load_model()
    if sess is None:
        return None

    assert _input_name is not None and _output_name is not None

    x = np.array([features], dtype=np.float32)
    outputs = sess.run([_output_name], {_input_name: x})
    raw = outputs[0]

    # Handle a couple of likely shapes: [1] or [[p]]
    if isinstance(raw, np.ndarray):
        if raw.ndim == 1:
            prob_high = float(raw[0])
        else:
            prob_high = float(raw[0][0])
    else:
        prob_high = float(raw)

    # Map probability to label
    if prob_high >= 0.7:
        label = "high"
    elif prob_high >= 0.4:
        label = "medium"
    else:
        label = "low"

    return {
        "model_risk_label": label,
        "model_prob_high": prob_high,
    }
