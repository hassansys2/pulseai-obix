# app/routers/readings.py
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user

router = APIRouter(
    prefix="/patients/{patient_id}/readings",
    tags=["readings"],
)


@router.post("/", response_model=schemas.FetalReadingOut)
def add_reading_for_patient(
    patient_id: int,
    reading_in: schemas.FetalReadingCreate,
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

    reading = models.FetalReading(
        patient_id=patient_id,
        fetal_heart_rate=reading_in.fetal_heart_rate,
        contraction_intensity=reading_in.contraction_intensity,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading


@router.get("/", response_model=List[schemas.FetalReadingOut])
def list_readings_for_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    # Optional: still ensure patient exists (nicer errors)
    patient = db.query(models.Patient).filter(models.Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found",
        )

    readings = (
        db.query(models.FetalReading)
        .filter(models.FetalReading.patient_id == patient_id)
        .order_by(models.FetalReading.timestamp.desc())
        .all()
    )
    return readings

@router.post("/", response_model=schemas.FetalReadingOut)
def create_reading(
    patient_id: int,
    reading_in: schemas.FetalReadingCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    patient = db.query(models.Patient).filter(
        models.Patient.id == patient_id,
        models.Patient.owner_id == current_user.id,
    ).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    reading = models.FetalReading(
        patient_id=patient.id,
        fetal_heart_rate=reading_in.fetal_heart_rate,
        contraction_intensity=reading_in.contraction_intensity,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading

@router.get("/", response_model=List[schemas.FetalReadingOut])
def list_readings(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    patient = db.query(models.Patient).filter(
        models.Patient.id == patient_id,
        models.Patient.owner_id == current_user.id,
    ).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    readings = db.query(models.FetalReading).filter(
        models.FetalReading.patient_id == patient.id
    ).order_by(models.FetalReading.timestamp.desc()).all()

    return readings