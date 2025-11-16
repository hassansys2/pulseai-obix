# app/routers/risk.py
from typing import Optional, List
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..deps import get_current_user

router = APIRouter(
    prefix="/patients/{patient_id}/risk",
    tags=["risk"],
)


def compute_risk_from_readings(readings: List[models.FetalReading]) -> dict:
    """
    Very simple rule-based 'risk scoring' to mimic AI logic:

    - Look at last N readings (e.g. 10).
    - Compute avg heart rate and avg contraction intensity.
    - Apply toy rules to classify risk as low / medium / high.
    """

    if not readings:
        return {
            "risk_level": "unknown",
            "reason": "No readings available",
            "avg_heart_rate": None,
            "avg_contraction_intensity": None,
        }

    avg_hr = sum(r.fetal_heart_rate for r in readings) / len(readings)
    avg_ci = sum(r.contraction_intensity for r in readings) / len(readings)

    # Toy logic – purely for interview demo:
    # - High risk if avg_hr outside typical 110–160 bpm or strong contractions
    # - Medium if borderline
    # - Low otherwise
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
        "risk_level": level,
        "reason": reason,
        "avg_heart_rate": avg_hr,
        "avg_contraction_intensity": avg_ci,
        "num_readings_used": len(readings),
    }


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

    result = compute_risk_from_readings(readings)
    result.update(
        {
            "patient_id": patient_id,
            "window_minutes": minutes,
        }
    )
    return result
