"""patients (spec V2 section 37).

Field-set ruling (see docs/spec_conflicts.md C13):
  - `age` is intentionally NOT stored; it is derived from `birthday`.
  - `age_years` is a self-reported fallback for patients whose birth date is
    unknown; it is never used to fabricate a birthday. The two are mutually
    exclusive: a known birthday always wins and clears the fallback.
  - `id_card` is intentionally NOT stored at all (data-safety decision).
  - V1-only emergency contact fields are kept; they are additive and harmless.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship as orm_relationship

from app.db.base import Base, Timestamped, UUIDPk


class Patient(Base, UUIDPk, Timestamped):
    __tablename__ = "patients"

    hospital_number: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    # Sex: MALE | FEMALE | OTHER | UNKNOWN
    sex: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")
    birthday: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Fallback when only the age is known. Recorded on the day the form was
    # submitted so the value is never silently aged forward.
    age_years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    age_recorded_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # The legacy columns mirror the first contact for older clients.
    emergency_contact: Mapped[str | None] = mapped_column(String(128), nullable=True)
    emergency_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)

    emergency_contacts: Mapped[list[PatientEmergencyContact]] = orm_relationship(
        cascade="all, delete-orphan", order_by="PatientEmergencyContact.position"
    )

    # ---- Parkinson related ----
    # DominantHand: LEFT | RIGHT | AMBIDEXTROUS | UNKNOWN
    dominant_hand: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")
    # AffectedSide: LEFT | RIGHT | BILATERAL | UNKNOWN
    affected_side: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")
    # OnsetSide: LEFT | RIGHT | UNKNOWN (UNKNOWN means "unclear / not recorded").
    # Never derived from affected_side; historical rows stay UNKNOWN.
    onset_side: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")
    diagnosis_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    disease_duration_years: Mapped[float | None] = mapped_column(nullable=True)
    current_stage: Mapped[str | None] = mapped_column(String(64), nullable=True)

    current_medications: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_medication_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # MedicationState: ON | OFF | UNKNOWN. Must be preserved for longitudinal comparison.
    medication_state: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")
    # MedicationUseStatus: USING | NOT_USING | UNKNOWN (UNKNOWN means unclear / not recorded).
    # Independent from medication_state: an OFF period does not mean "not using medication".
    # Never derived from medication_state; historical rows stay UNKNOWN.
    medication_use_status: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")

    # ---- other medical history ----
    symptom_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    medical_history: Mapped[str | None] = mapped_column(Text, nullable=True)
    comorbidities: Mapped[str | None] = mapped_column(Text, nullable=True)
    allergies: Mapped[str | None] = mapped_column(Text, nullable=True)
    surgery_history: Mapped[str | None] = mapped_column(Text, nullable=True)
    rehab_history: Mapped[str | None] = mapped_column(Text, nullable=True)
    doctor_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)

    @property
    def age(self) -> int | None:
        """Derived age. Not persisted, so it can never go stale."""
        if not self.birthday:
            return None
        today = date.today()
        return (
            today.year
            - self.birthday.year
            - ((today.month, today.day) < (self.birthday.month, self.birthday.day))
        )

    @property
    def age_source(self) -> str | None:
        """Where the age comes from; exact birthday or the self-reported fallback."""
        if self.birthday is not None:
            return "BIRTHDAY"
        if self.age_years is not None:
            return "SELF_REPORTED"
        return None


class PatientEmergencyContact(Base, UUIDPk):
    __tablename__ = "patient_emergency_contacts"

    patient_id: Mapped[str] = mapped_column(
        ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    relationship: Mapped[str | None] = mapped_column(String(128), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
