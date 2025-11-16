# app/ml_model.py
import os
import logging
from typing import Optional, Dict, List

import numpy as np
import onnxruntime as ort

logger = logging.getLogger("obix.ml_model")

MODEL_PATH = os.getenv("FETAL_RISK_MODEL_PATH", "/app/models/fetal_risk.onnx")

_session: Optional[ort.InferenceSession] = None
_input_name: Optional[str] = None
_output_name: Optional[str] = None


def _load_model() -> Optional[ort.InferenceSession]:
    global _session, _input_name, _output_name

    if _session is not None:
        return _session

    if not os.path.exists(MODEL_PATH):
        logger.warning("ONNX model not found at %s", MODEL_PATH)
        return None

    logger.info("Loading ONNX model from %s", MODEL_PATH)
    _session = ort.InferenceSession(
        MODEL_PATH,
        providers=["CPUExecutionProvider"],
    )
    _input_name = _session.get_inputs()[0].name
    _output_name = _session.get_outputs()[0].name
    logger.info(
        "ONNX model loaded. input_name=%s output_name=%s providers=%s",
        _input_name,
        _output_name,
        _session.get_providers(),
    )
    return _session


def predict_risk_from_features(features: List[float]) -> Optional[Dict]:
    sess = _load_model()
    if sess is None:
        return None

    assert _input_name is not None and _output_name is not None

    x = np.array([features], dtype=np.float32)
    logger.debug("Running ONNX model with features=%s", features)
    outputs = sess.run([_output_name], {_input_name: x})
    raw = outputs[0]

    if isinstance(raw, np.ndarray):
        if raw.ndim == 1:
            prob_high = float(raw[0])
        else:
            prob_high = float(raw[0][0])
    else:
        prob_high = float(raw)

    if prob_high >= 0.7:
        label = "high"
    elif prob_high >= 0.4:
        label = "medium"
    else:
        label = "low"

    logger.info(
        "Model prediction: label=%s prob_high=%.3f features=%s",
        label,
        prob_high,
        features,
    )

    return {
        "model_used": True,
        "model_risk_label": label,
        "model_prob_high": prob_high,
    }


def get_model_info() -> Dict:
    sess = _load_model()
    if sess is None:
        return {
            "loaded": False,
            "model_path": MODEL_PATH,
        }

    return {
        "loaded": True,
        "model_path": MODEL_PATH,
        "providers": sess.get_providers(),
        "input_name": _input_name,
        "output_name": _output_name,
    }
