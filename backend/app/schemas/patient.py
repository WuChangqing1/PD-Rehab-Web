"""Patient schemas."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.db.enums import (
    AffectedSide,
    DominantHand,
    MedicationState,
    MedicationUseStatus,
    OnsetSide,
    Sex,
)
from app.schemas.common import ORMModel


class EmergencyContactRead(ORMModel):
    id: str
    name: str | None
    relationship: str | None
    phone: str | None


class EmergencyContactWrite(BaseModel):
    id: str | None = Field(None, min_length=1, max_length=36)
    name: str | None = Field(None, max_length=128)
    relationship: str | None = Field(None, max_length=128)
    phone: str | None = Field(None, max_length=32)


def _nonblank_name(value: str | None) -> str:
    if value is None or not value.strip():
        raise ValueError("姓名不能为空白")
    return value


def _birthday_not_future(value: date | None) -> date | None:
    if value is not None and value > date.today():
        raise ValueError("出生日期不能晚于今天")
    return value


class PatientBase(BaseModel):
    hospital_number: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=128)
    sex: Sex = Sex.UNKNOWN
    birthday: date | None = None
    age_years: int | None = Field(None, ge=0, le=120, strict=True)
    phone: str | None = Field(None, max_length=32)
    address: str | None = Field(None, max_length=255)
    emergency_contact: str | None = Field(None, max_length=128)
    emergency_phone: str | None = Field(None, max_length=32)
    emergency_contacts: list[EmergencyContactWrite] = Field(default_factory=list)

    dominant_hand: DominantHand = DominantHand.UNKNOWN
    affected_side: AffectedSide = AffectedSide.UNKNOWN
    onset_side: OnsetSide = OnsetSide.UNKNOWN
    diagnosis_date: date | None = None
    disease_duration_years: float | None = Field(None, ge=0, le=100)
    current_stage: str | None = Field(None, max_length=64)

    current_medications: str | None = None
    last_medication_time: datetime | None = None
    medication_state: MedicationState = MedicationState.UNKNOWN
    medication_use_status: MedicationUseStatus = MedicationUseStatus.UNKNOWN

    symptom_description: str | None = None
    medical_history: str | None = None
    comorbidities: str | None = None
    allergies: str | None = None
    surgery_history: str | None = None
    rehab_history: str | None = None
    doctor_notes: str | None = None

    @field_validator('last_medication_time')
    @classmethod
    def medication_utc(cls,value):
        return value.astimezone(timezone.utc).replace(tzinfo=None) if value is not None and value.tzinfo else value

    validate_name = field_validator("name")(_nonblank_name)
    validate_birthday = field_validator("birthday")(_birthday_not_future)

    @field_validator("diagnosis_date")
    @classmethod
    def _diagnosis_not_future(cls, v: date | None) -> date | None:
        if v is not None and v > date.today():
            raise ValueError("确诊日期不能晚于今天")
        return v


class PatientCreate(PatientBase):
    # Explicit identifiers remain supported for existing import clients.
    hospital_number: str | None = Field(None,min_length=1,max_length=64)


class WebPatientCreate(PatientCreate):
    sex: Literal[Sex.MALE, Sex.FEMALE]


class PatientUpdate(BaseModel):
    """All fields optional for PATCH."""

    hospital_number: str | None = Field(None, min_length=1, max_length=64)
    expected_updated_at: datetime | None = None
    name: str | None = Field(None, min_length=1, max_length=128)
    sex: Sex | None = None
    birthday: date | None = None
    age_years: int | None = Field(None, ge=0, le=120, strict=True)
    phone: str | None = Field(None, max_length=32)
    address: str | None = Field(None, max_length=255)
    emergency_contact: str | None = Field(None, max_length=128)
    emergency_phone: str | None = Field(None, max_length=32)
    emergency_contacts: list[EmergencyContactWrite] = Field(default_factory=list)

    dominant_hand: DominantHand | None = None
    affected_side: AffectedSide | None = None
    onset_side: OnsetSide | None = None
    diagnosis_date: date | None = None
    disease_duration_years: float | None = Field(None, ge=0, le=100)
    current_stage: str | None = Field(None, max_length=64)

    current_medications: str | None = None
    last_medication_time: datetime | None = None
    medication_state: MedicationState | None = None
    medication_use_status: MedicationUseStatus | None = None

    symptom_description: str | None = None
    medical_history: str | None = None
    comorbidities: str | None = None
    allergies: str | None = None
    surgery_history: str | None = None
    rehab_history: str | None = None
    doctor_notes: str | None = None

    validate_name = field_validator("name")(_nonblank_name)
    validate_birthday = field_validator("birthday")(_birthday_not_future)

    @field_validator('last_medication_time','expected_updated_at')
    @classmethod
    def dates_utc(cls,value):
        return value.astimezone(timezone.utc).replace(tzinfo=None) if value is not None and value.tzinfo else value

    @field_validator('sex','dominant_hand','affected_side','onset_side','medication_state','medication_use_status')
    @classmethod
    def required_not_null(cls,value):
        if value is None:raise ValueError('必填字段不能清空')
        return value


class PatientRead(ORMModel):
    id: str
    hospital_number: str
    name: str
    sex: str
    birthday: date | None
    age: int | None = None
    age_years: int | None
    age_recorded_on: date | None
    age_source: str | None = None
    phone: str | None
    address: str | None
    emergency_contact: str | None
    emergency_phone: str | None
    emergency_contacts: list[EmergencyContactRead]

    dominant_hand: str
    affected_side: str
    onset_side: str
    diagnosis_date: date | None
    disease_duration_years: float | None
    current_stage: str | None

    current_medications: str | None
    last_medication_time: datetime | None
    medication_state: str
    medication_use_status: str

    symptom_description: str | None
    medical_history: str | None
    comorbidities: str | None
    allergies: str | None
    surgery_history: str | None
    rehab_history: str | None
    doctor_notes: str | None

    is_deleted: bool
    created_at: datetime
    updated_at: datetime


class PatientListItem(ORMModel):
    """Row shape for the patient list table."""

    id: str
    hospital_number: str
    name: str
    sex: str
    age: int | None = None
    age_years: int | None
    age_recorded_on: date | None
    age_source: str | None = None
    affected_side: str
    dominant_hand: str
    disease_duration_years: float | None
    medication_state: str
    # Soft-deleted rows stay in the list when include_deleted is set; the UI uses
    # this to show the state and offer restore instead of the normal actions.
    is_deleted: bool = False
    last_assessment_at: datetime | None = None
    last_training_at: datetime | None = None
