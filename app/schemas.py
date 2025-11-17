from datetime import datetime
from pydantic import BaseModel, EmailStr
from typing import Optional


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: Optional[str]

    class Config:
        from_attributes = True


class PatientCreate(BaseModel):
    mrn: str
    name: str
    gestational_age_weeks: Optional[int] = None


class PatientOut(BaseModel):
    id: int
    mrn: str
    name: str
    gestational_age_weeks: Optional[int]

    class Config:
        from_attributes = True


class FetalReadingCreate(BaseModel):
    fetal_heart_rate: float
    contraction_intensity: float


class FetalReadingOut(BaseModel):
    id: int
    patient_id: int
    fetal_heart_rate: float
    contraction_intensity: float
    timestamp: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    email: Optional[str] = None