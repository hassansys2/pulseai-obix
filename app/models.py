from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    role = Column(String, default="doctor")


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    mrn = Column(String, unique=True, index=True)  # medical record number
    name = Column(String, nullable=False)
    gestational_age_weeks = Column(Integer, nullable=True)


class FetalReading(Base):
    __tablename__ = "fetal_readings"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    fetal_heart_rate = Column(Float, nullable=False)
    contraction_intensity = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

    patient = relationship("Patient", backref="readings")

class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, index=True)

    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    assessed_at = Column(DateTime, default=datetime.utcnow, index=True)

    # rule-based
    rule_risk_level = Column(String, nullable=False)
    rule_reason = Column(String, nullable=False)
    rule_avg_heart_rate = Column(Float, nullable=True)
    rule_avg_contraction_intensity = Column(Float, nullable=True)
    rule_num_readings_used = Column(Integer, nullable=False, default=0)

    # model-based
    model_used = Column(Integer, nullable=False, default=0)  # 0/1
    model_risk_label = Column(String, nullable=True)
    model_prob_high = Column(Float, nullable=True)

    patient = relationship("Patient", backref="risk_assessments")
