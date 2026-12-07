"""Patient service: CRUD with soft delete and search."""

from __future__ import annotations

import re
from datetime import date, datetime

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.db.models.patient_number import PatientNumberAllocation

from app.core.errors import APIError, ErrorCode, conflict, not_found
from app.db.base import utcnow
from app.db.enums import Sex
from app.db.models.patient import PatientEmergencyContact
from app.db.models import (
    AssessmentSession,
    FunctionalAssessment,
    Patient,
    PianoSession,
    PoseSession,
)
from app.schemas.patient import EmergencyContactWrite, PatientCreate, PatientUpdate


def _get_or_404(
    db: Session, patient_id: str, *, include_deleted: bool = False, lock: bool = False
) -> Patient:
    stmt = select(Patient).where(Patient.id == patient_id)
    if not include_deleted:
        stmt = stmt.where(Patient.is_deleted.is_(False))
    if lock:
        stmt = stmt.with_for_update()
    patient = db.execute(stmt).scalar_one_or_none()
    if patient is None:
        raise not_found("患者不存在或已被删除。", {"patient_id": patient_id})
    return patient


def _assert_hospital_number_free(
    db: Session, hospital_number: str, *, exclude_id: str | None = None
) -> None:
    stmt = select(Patient.__table__.c.id).where(Patient.__table__.c.hospital_number == hospital_number)
    if exclude_id:
        stmt = stmt.where(Patient.__table__.c.id != exclude_id)
    if db.execute(stmt).first() is not None:
        raise conflict(
            f"患者编号 {hospital_number} 已存在。",
            {"hospital_number": hospital_number},
        )


def _normalize_age_fields(data: dict, patient: Patient | None = None) -> None:
    """Keep birthday and the self-reported age mutually exclusive.

    A known birthday always wins and clears the fallback. Recording an age
    clears any birthday and stamps the record date server-side, so a wrong
    device clock can never backdate the value.
    """
    known_birthday = data.get("birthday")
    if known_birthday is not None and patient is not None and known_birthday == patient.birthday:
        data.pop("birthday")
        data.pop("age_years", None)
    elif known_birthday is not None:
        data["age_years"] = None
        data["age_recorded_on"] = None
    elif "age_years" in data:
        if patient is not None and data["age_years"] == patient.age_years:
            data.pop("age_years")
        elif data["age_years"] is None:
            data["age_recorded_on"] = None
        else:
            data["birthday"] = None
            data["age_recorded_on"] = date.today()


CONTACT_FIELDS = ("name", "relationship", "phone")
LEGACY_CONTACT_FIELDS = ("emergency_contact", "emergency_phone")
CONTACT_PHONE = re.compile(r"\+?[0-9(][0-9 ().-]*")


def _valid_contact_phone(value: str | None) -> bool:
    phone = (value or "").strip()
    return bool(CONTACT_PHONE.fullmatch(phone) and 7 <= sum("0" <= char <= "9" for char in phone) <= 20)


def _profile_validation(message: str) -> APIError:
    return APIError(422, ErrorCode.VALIDATION_ERROR, message)


def _replace_contacts(
    previous: list[PatientEmergencyContact], incoming: list[EmergencyContactWrite]
) -> list[PatientEmergencyContact]:
    by_id = {contact.id: contact for contact in previous}
    contacts = []
    for index, incoming_contact in enumerate(incoming):
        current = None
        if incoming_contact.id is not None:
            current = by_id.pop(incoming_contact.id, None)
            if current is None:
                raise _profile_validation("紧急联系人编号不存在或重复。")
        values = incoming_contact.model_dump(exclude={"id"})
        if current is not None and all(getattr(current, field) == values[field] for field in CONTACT_FIELDS):
            contacts.append(current)
            continue
        if (
            not all(value and value.strip() for value in values.values())
            or not _valid_contact_phone(incoming_contact.phone)
        ):
            raise _profile_validation(f"请填写第 {index + 1} 位紧急联系人的姓名、关系及有效电话。")
        if current is None:
            current = PatientEmergencyContact(**values)
        else:
            for field, value in values.items():
                setattr(current, field, value)
        contacts.append(current)
    return contacts


def _legacy_contacts(
    previous: list[PatientEmergencyContact], name: str | None, phone: str | None
) -> list[PatientEmergencyContact]:
    if name is None and phone is None:
        return previous[1:]
    if not previous:
        return [PatientEmergencyContact(name=name, phone=phone)]
    previous[0].name = name
    previous[0].phone = phone
    return previous


def _save_contacts(patient: Patient, contacts: list[PatientEmergencyContact]) -> None:
    for position, contact in enumerate(contacts):
        contact.position = position
    patient.emergency_contacts = contacts
    first = contacts[0] if contacts else None
    patient.emergency_contact = first.name if first else None
    patient.emergency_phone = first.phone if first else None


def create_patient(db: Session, payload: PatientCreate, *, created_by: str | None = None) -> Patient:
    data = payload.model_dump(exclude={"emergency_contacts"})
    if "emergency_contacts" in payload.model_fields_set:
        contacts = _replace_contacts([], payload.emergency_contacts)
    else:
        contacts = _legacy_contacts([], data["emergency_contact"], data["emergency_phone"])
    _normalize_age_fields(data)
    automatic=payload.hospital_number is None
    while True:
        if automatic:
            reservation=PatientNumberAllocation()
            db.add(reservation)
            db.flush()  # Database-native identity; SQLite obtains its write lock here.
            number=f'P{reservation.id:06d}'
        else:
            number=payload.hospital_number
            _assert_hospital_number_free(db,number)
        try:
            # Preserve the reservation on a legacy/manual-number collision.
            with db.begin_nested():
                patient=Patient(**{**data,'hospital_number':number})
                _save_contacts(patient, contacts)
                db.add(patient)
                db.flush()
            patient_id = patient.id
            db.commit()
            allowed_ids = db.info.get("authorized_patient_ids")
            if allowed_ids is not None:
                # The request's scope predates creation of this patient.
                db.info["authorized_patient_ids"] = (*allowed_ids, patient_id)
            db.refresh(patient)
            return patient
        except IntegrityError:
            # A duplicate number is recoverable. Other integrity errors must
            # propagate rather than consuming reservations in an endless loop.
            # Locking read also sees the latest committed row on MySQL.
            collision = db.execute(
                select(Patient.__table__.c.id).where(Patient.__table__.c.hospital_number == number).with_for_update()
            ).first() is not None
            if automatic and collision:
                continue
            db.rollback()
            if collision:
                raise conflict('患者编号已存在。',{'hospital_number':number}) from None
            raise


def get_patient(db: Session, patient_id: str) -> Patient:
    return _get_or_404(db, patient_id)


def list_patients(
    db: Session,
    *,
    search: str | None = None,
    medication_state: str | None = None,
    affected_side: str | None = None,
    include_deleted: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Patient], int]:
    stmt = select(Patient)
    count_stmt = select(func.count()).select_from(Patient)

    conditions = []
    if not include_deleted:
        conditions.append(Patient.is_deleted.is_(False))
    if search:
        like = f"%{search.strip()}%"
        conditions.append(
            or_(
                Patient.name.like(like),
                Patient.hospital_number.like(like),
                Patient.phone.like(like),
            )
        )
    if medication_state:
        conditions.append(Patient.medication_state == medication_state)
    if affected_side:
        conditions.append(Patient.affected_side == affected_side)

    for cond in conditions:
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    total = db.execute(count_stmt).scalar_one()
    stmt = stmt.order_by(Patient.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    return list(db.execute(stmt).scalars().all()), total


def update_patient(
    db: Session, patient_id: str, payload: PatientUpdate, *, web: bool = False
) -> Patient:
    patient = _get_or_404(db, patient_id, lock=True)
    data = payload.model_dump(exclude_unset=True)
    expected = data.pop("expected_updated_at", None)
    replace_contacts = "emergency_contacts" in data
    data.pop("emergency_contacts", None)
    legacy = {field: data.pop(field) for field in LEGACY_CONTACT_FIELDS if field in data}
    has_write = bool(data or legacy or replace_contacts)
    _normalize_age_fields(data, patient)
    if "hospital_number" in data and data.pop("hospital_number") != patient.hospital_number:
        raise conflict("患者编号为稳定标识，不可修改。")
    if web and "sex" in data:
        if data["sex"] == patient.sex:
            data.pop("sex")
        elif data["sex"] not in (Sex.MALE, Sex.FEMALE):
            raise _profile_validation("性别只能改为男或女。")

    if has_write:
        # The parent write gates collection changes and obtains SQLite's write
        # lock before the children are read. The version applies to both tables.
        stmt = update(Patient).where(Patient.id == patient_id, Patient.is_deleted.is_(False))
        if expected is not None:
            stmt = stmt.where(Patient.updated_at == expected)
        changed = db.execute(
            stmt.values(**data, updated_at=utcnow()).execution_options(synchronize_session=False)
        )
        if changed.rowcount != 1:
            db.rollback()
            raise conflict("档案已被其他操作更新，请刷新后重新编辑。")

    if replace_contacts or legacy:
        try:
            db.refresh(patient)
            previous = list(patient.emergency_contacts)
            if replace_contacts:
                contacts = _replace_contacts(previous, payload.emergency_contacts)
            else:
                contacts = _legacy_contacts(
                    previous,
                    legacy.get("emergency_contact", patient.emergency_contact),
                    legacy.get("emergency_phone", patient.emergency_phone),
                )
            _save_contacts(patient, contacts)
        except APIError:
            db.rollback()
            raise
    if 'name' in data:
        from app.db.models import MobileAccount, StaffUser
        linked=select(MobileAccount.user_id).where(MobileAccount.patient_id==patient_id)
        db.execute(update(StaffUser).where(StaffUser.id.in_(linked)).values(display_name=data['name']))
    db.commit()
    db.refresh(patient)
    return patient


def soft_delete_patient(db: Session, patient_id: str) -> Patient:
    """Soft delete only: medical history must never be destroyed."""
    patient = _get_or_404(db, patient_id)
    patient.is_deleted = True
    db.commit()
    db.refresh(patient)
    return patient


def restore_patient(db: Session, patient_id: str) -> Patient:
    patient = _get_or_404(db, patient_id, include_deleted=True)
    patient.is_deleted = False
    db.commit()
    db.refresh(patient)
    return patient


# --------------------------------------------------------------- list helpers
def last_activity_map(db: Session, patient_ids: list[str]) -> dict[str, dict[str, datetime | None]]:
    """Latest assessment and training timestamps per patient, in two queries."""
    out: dict[str, dict[str, datetime | None]] = {
        pid: {"last_assessment_at": None, "last_training_at": None} for pid in patient_ids
    }
    if not patient_ids:
        return out

    last_assessment = dict(
        db.execute(
            select(AssessmentSession.patient_id, func.max(AssessmentSession.created_at))
            .where(AssessmentSession.patient_id.in_(patient_ids))
            .group_by(AssessmentSession.patient_id)
        ).all()
    )
    training_rows = db.execute(
        select(PianoSession.patient_id, PianoSession.started_at, PianoSession.completed_at)
        .where(PianoSession.patient_id.in_(patient_ids))
    ).all()
    pose_rows = db.execute(
        select(PoseSession.patient_id, PoseSession.started_at, PoseSession.completed_at)
        .where(PoseSession.patient_id.in_(patient_ids))
    ).all()

    for pid, started, completed in list(training_rows) + list(pose_rows):
        stamp = completed or started
        if stamp is None:
            continue
        current = out.get(pid, {}).get("last_training_at")
        if current is None or stamp > current:
            out[pid]["last_training_at"] = stamp

    functional_rows = db.execute(
        select(FunctionalAssessment.patient_id, func.max(FunctionalAssessment.performed_at))
        .where(FunctionalAssessment.patient_id.in_(patient_ids))
        .group_by(FunctionalAssessment.patient_id)
    ).all()

    for pid in patient_ids:
        out[pid]["last_assessment_at"] = last_assessment.get(pid)
        functional = dict(functional_rows).get(pid)
        if functional is not None:
            current = out[pid]["last_assessment_at"]
            if current is None or functional > current:
                out[pid]["last_assessment_at"] = functional
    return out


def patient_counts(db: Session) -> dict[str, int]:
    """Counts used by the dashboard."""
    total = db.execute(
        select(func.count()).select_from(Patient).where(Patient.is_deleted.is_(False))
    ).scalar_one()
    return {"total_patients": int(total)}


def today_counts(db: Session) -> dict[str, int]:
    today = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    assessments = db.execute(
        select(func.count())
        .select_from(AssessmentSession)
        .where(AssessmentSession.created_at >= today)
    ).scalar_one()

    piano = db.execute(
        select(func.count())
        .select_from(PianoSession)
        .where(PianoSession.started_at.is_not(None), PianoSession.started_at >= today)
    ).scalar_one()
    pose = db.execute(
        select(func.count())
        .select_from(PoseSession)
        .where(PoseSession.started_at.is_not(None), PoseSession.started_at >= today)
    ).scalar_one()

    return {
        "today_assessments": int(assessments),
        "today_trainings": int(piano) + int(pose),
    }


def recent_patients(db: Session, limit: int = 5) -> list[Patient]:
    stmt = (
        select(Patient)
        .where(Patient.is_deleted.is_(False))
        .order_by(Patient.created_at.desc())
        .limit(limit)
    )
    return list(db.execute(stmt).scalars().all())


def recent_assessments(db: Session, limit: int = 5) -> list[AssessmentSession]:
    stmt = select(AssessmentSession).order_by(AssessmentSession.created_at.desc()).limit(limit)
    return list(db.execute(stmt).scalars().all())
