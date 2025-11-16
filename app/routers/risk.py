# app/routers/risk.py
from typing import Optional, List
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..deps import get_current_user
from .. import ml_model   # <--- NEW import

router = APIRouter(
    prefix="/patients/{patient_id}/risk",
    tags=["risk"],
)


def compute_rule_based_risk(readings: List[models.FetalReading]) -> dict:
    if not readings:
        return {
            "rule_risk_level": "unknown",
            "rule_reason": "No readings available",
            "rule_avg_heart_rate": None,
            "rule_avg_contraction_intensity": None,
            "rule_num_readings_used": 0,
        }

    avg_hr = sum(r.fetal_heart_rate for r in readings) / len(readings)
    avg_ci = sum(r.contraction_intensity for r in readings) / len(readings)

    if avg_hr < 110 or avg_hr > 160 or avg_ci > 0.8:
        level = "high"
        reason = "Abnormal average fetal heart rate or high contraction intensity"
    elif avg_hr < 120 or avg_hr > 150 or avg_ci > 0.5:
        level = "medium"
        reason = "Borderline fetal heart rate or moderate contraction intensity"
    else:
        level = "low"
        reason = "Readings within normal range"

    return {
        "rule_risk_level": level,
        "rule_reason": reason,
        "rule_avg_heart_rate": avg_hr,
        "rule_avg_contraction_intensity": avg_ci,
        "rule_num_readings_used": len(readings),
    }


def build_feature_vector(readings: List[models.FetalReading]) -> Optional[list]:
    """
    Build a simple feature vector for the ONNX model.
    Example features:
      [avg_hr, avg_ci, hr_std, ci_std, num_readings]
    """
    if not readings:
        return None

    import math

    hrs = [r.fetal_heart_rate for r in readings]
    cis = [r.contraction_intensity for r in readings]

    avg_hr = sum(hrs) / len(hrs)
    avg_ci = sum(cis) / len(cis)

    if len(hrs) > 1:
        hr_var = sum((h - avg_hr) ** 2 for h in hrs) / (len(hrs) - 1)
        ci_var = sum((c - avg_ci) ** 2 for c in cis) / (len(cis) - 1)
        hr_std = math.sqrt(hr_var)
        ci_std = math.sqrt(ci_var)
    else:
        hr_std = 0.0
        ci_std = 0.0

    num = float(len(hrs))

    return [avg_hr, avg_ci, hr_std, ci_std, num]


@router.get("/")
def get_patient_risk_score(
    patient_id: int,
    minutes: Optional[int] = Query(
        60,
        description="Look at readings from the last N minutes (default: 60).",
    ),
    max_readings: Optional[int] = Query(
        10,
        description="Maximum number of most recent readings to consider.",
    ),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    # Ensure patient exists
    patient = db.query(models.Patient).filter(models.Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found",
        )

    cutoff_time = datetime.utcnow() - timedelta(minutes=minutes)

    readings_query = (
        db.query(models.FetalReading)
        .filter(
            models.FetalReading.patient_id == patient_id,
            models.FetalReading.timestamp >= cutoff_time,
        )
        .order_by(models.FetalReading.timestamp.desc())
    )

    if max_readings:
        readings_query = readings_query.limit(max_readings)

    readings = readings_query.all()

    # 1) Rule-based risk (always available)
    rule_result = compute_rule_based_risk(readings)

    # 2) ONNX model risk (if model file exists)
    features = build_feature_vector(readings)
    model_result = None
    if features is not None:
        model_result = ml_model.predict_risk_from_features(features)

    response = {
        "patient_id": patient_id,
        "window_minutes": minutes,
        **rule_result,
    }

    if model_result is not None:
        response.update(model_result)
    else:
        response["model_used"] = False

    return response
