# app/routers/risk.py
import logging
from typing import Optional, List
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..deps import get_current_user
from .. import ml_model   # <--- NEW import
from .. import schemas

logger = logging.getLogger("obix.risk")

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
    minutes: Optional[int] = Query(60),
    max_readings: Optional[int] = Query(10),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    # Ensure patient exists
    patient = db.query(models.Patient).filter(models.Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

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
    model_result = ml_model.predict_risk_from_features(features) if features else None

    response = {
        "patient_id": patient_id,
        "window_minutes": minutes,
        **rule_result,
    }

    if model_result is not None:
        response.update(model_result)
    else:
        response["model_used"] = False

    logger.info(
        "Computing risk for patient_id=%s window=%s_minutes readings=%s",
        patient_id,
        minutes,
        len(readings),
    )

    if features:
        logger.debug("Feature vector for patient_id=%s: %s", patient_id, features)

    if model_result is not None:
        logger.info(
            "Model risk for patient_id=%s: label=%s prob_high=%.3f",
            patient_id,
            model_result.get("model_risk_label"),
            model_result.get("model_prob_high"),
        )
    else:
        logger.info("No model prediction used for patient_id=%s", patient_id)

    assessment = models.RiskAssessment(
        patient_id=patient_id,
        rule_risk_level=rule_result["rule_risk_level"],
        rule_reason=rule_result["rule_reason"],
        rule_avg_heart_rate=rule_result["rule_avg_heart_rate"],
        rule_avg_contraction_intensity=rule_result["rule_avg_contraction_intensity"],
        rule_num_readings_used=rule_result["rule_num_readings_used"],
        model_used=1 if response.get("model_used") else 0,
        model_risk_label=response.get("model_risk_label"),
        model_prob_high=response.get("model_prob_high"),
    )
    db.add(assessment)
    db.commit()

    return response

@router.get("/history", response_model=List[schemas.RiskAssessmentOut])
def get_patient_risk_history(
    patient_id: int,
    limit: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    # Ensure patient belongs to current user
    patient = db.query(models.Patient).filter(
        models.Patient.id == patient_id,
        models.Patient.owner_id == current_user.id,
    ).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    history = (
        db.query(models.RiskAssessment)
        .filter(models.RiskAssessment.patient_id == patient_id)
        .order_by(models.RiskAssessment.assessed_at.desc())
        .limit(limit)
        .all()
    )
    return history

@router.get("/alerts/high")
def get_high_risk_alerts(
    minutes: int = Query(60, ge=1, le=1440),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Returns patients belonging to the current user who have a HIGH risk
    assessment in the last `minutes`.
    """

    cutoff = datetime.utcnow() - timedelta(minutes=minutes)

    q = (
        db.query(models.RiskAssessment, models.Patient)
        .join(models.Patient, models.RiskAssessment.patient_id == models.Patient.id)
        .filter(
            models.Patient.owner_id == current_user.id,
            models.RiskAssessment.assessed_at >= cutoff,
            (
                (models.RiskAssessment.model_used == 1)
                & (models.RiskAssessment.model_risk_label == "high")
            )
            | (
                (models.RiskAssessment.model_used == 0)
                & (models.RiskAssessment.rule_risk_level == "high")
            ),
        )
        .order_by(models.RiskAssessment.assessed_at.desc())
    )

    results = q.all()

    # Shape a simple response structure
    alerts = []
    for assessment, patient in results:
        alerts.append(
            {
                "patient_id": patient.id,
                "patient_name": patient.name,
                "mrn": patient.mrn,
                "assessed_at": assessment.assessed_at,
                "risk_level": assessment.model_risk_label or assessment.rule_risk_level,
                "model_used": bool(assessment.model_used),
                "model_prob_high": assessment.model_prob_high,
            }
        )

    return {"window_minutes": minutes, "alerts": alerts}
