# ml/train_fetal_risk_model.py

from __future__ import annotations

import random
from pathlib import Path
from typing import Tuple

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType


BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"
MODELS_DIR.mkdir(exist_ok=True)
ONNX_PATH = MODELS_DIR / "fetal_risk.onnx"

def generate_sample() -> Tuple[np.ndarray, int]:
    """
    Generate one synthetic feature vector + label.

    Features (same as build_feature_vector):
      0: avg_hr        (avg fetal heart rate)
      1: avg_ci        (avg contraction intensity)
      2: hr_std        (std dev of heart rate)
      3: ci_std        (std dev of contractions)
      4: num_readings  (number of readings used)

    Label:
      1 = high risk, 0 = not high risk
    """
    # num readings between 1 and 20
    num_readings = random.randint(1, 20)

    # choose base scenario (normal / borderline / abnormal)
    scenario = random.choices(
        ["normal", "borderline", "abnormal"],
        weights=[0.5, 0.3, 0.2],
        k=1,
    )[0]

    if scenario == "normal":
        avg_hr = random.gauss(140, 8)        # centered inside 110–160
        avg_ci = random.uniform(0.1, 0.4)
    elif scenario == "borderline":
        avg_hr = random.choice([
            random.gauss(120, 5),            # low borderline
            random.gauss(150, 5),            # high borderline
        ])
        avg_ci = random.uniform(0.4, 0.7)
    else:  # abnormal
        avg_hr = random.choice([
            random.gauss(100, 6),            # too low
            random.gauss(170, 6),            # too high
        ])
        avg_ci = random.uniform(0.6, 1.0)

    # std deviations - generally bigger when abnormal
    hr_std = abs(random.gauss(5 if scenario == "normal" else 10, 3))
    ci_std = abs(random.gauss(0.1 if scenario == "normal" else 0.2, 0.05))

    # rule-based label, similar to your rule in risk.py
    high_hr = avg_hr < 110 or avg_hr > 160
    high_ci = avg_ci > 0.8
    borderline = avg_hr < 120 or avg_hr > 150 or avg_ci > 0.5

    if high_hr or high_ci:
        label = 1  # high risk
    elif borderline:
        # sometimes treat borderline as high to add noise
        label = 1 if random.random() < 0.3 else 0
    else:
        label = 0

    features = np.array(
        [avg_hr, avg_ci, hr_std, ci_std, float(num_readings)],
        dtype=np.float32,
    )
    return features, label


def build_dataset(n_samples: int = 5000) -> Tuple[np.ndarray, np.ndarray]:
    X = []
    y = []
    for _ in range(n_samples):
        f, lbl = generate_sample()
        X.append(f)
        y.append(lbl)
    return np.vstack(X), np.array(y, dtype=np.int64)


def main():
    print("Generating synthetic dataset...")
    X, y = build_dataset(5000)
    print("Dataset shape:", X.shape, y.shape)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print("Training LogisticRegression model...")
    clf = LogisticRegression(max_iter=200)
    clf.fit(X_train, y_train)

    print("Evaluating on test set...")
    y_pred = clf.predict(X_test)
    print(classification_report(y_test, y_pred, digits=3))

    print(f"Exporting model to ONNX at: {ONNX_PATH}")
    initial_type = [("input", FloatTensorType([None, 5]))]  # 5 features
    onnx_model = convert_sklearn(clf, initial_types=initial_type)

    with open(ONNX_PATH, "wb") as f:
        f.write(onnx_model.SerializeToString())

    print("Done!")
    print(f"ONNX model saved at: {ONNX_PATH}")


# if __name__ == "__main__":
main()
