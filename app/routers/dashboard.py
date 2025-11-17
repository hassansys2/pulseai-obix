from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..deps import get_current_user

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    now = datetime.utcnow()
    last_24h = now - timedelta(hours=24)

    total_patients = (
        db.query(models.Patient)
        .filter(models.Patient.owner_id == current_user.id)
        .count()
    )

    readings_last_24h = (
        db.query(models.FetalReading)
        .join(models.Patient, models.FetalReading.patient_id == models.Patient.id)
        .filter(
            models.Patient.owner_id == current_user.id,
            models.FetalReading.timestamp >= last_24h,
        )
        .count()
    )

    high_risk_last_24h = (
        db.query(models.RiskAssessment)
        .join(models.Patient, models.RiskAssessment.patient_id == models.Patient.id)
        .filter(
            models.Patient.owner_id == current_user.id,
            models.RiskAssessment.assessed_at >= last_24h,
            (
                (models.RiskAssessment.model_used == 1)
                & (models.RiskAssessment.model_risk_label == "high")
            )
            | (
                (models.RiskAssessment.model_used == 0)
                & (models.RiskAssessment.rule_risk_level == "high")
            ),
        )
        .count()
    )

    return {
        "total_patients": total_patients,
        "readings_last_24h": readings_last_24h,
        "high_risk_assessments_last_24h": high_risk_last_24h,
        "window_hours": 24,
    }
