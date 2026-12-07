from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from threading import Barrier

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.errors import APIError
from app.db.base import Base

from app.db.models import Patient, PatientAccessGrant
from app.schemas.patient import PatientCreate, PatientUpdate
from app.services import patient_service


def contact(name, phone, relationship="Family"):
    return {"name": name, "phone": phone, "relationship": relationship}


def test_contacts_and_symptoms_update_atomically(app_client, auth_headers, patient_payload):
    contacts = [contact("One", "001234567"), contact("Two", "+86 (01) 000-12")]
    response = app_client.post("/api/patients", headers=auth_headers, json={
        **patient_payload, "emergency_contacts": contacts, "symptom_description": "症状记录",
    })
    assert response.status_code == 201
    first = response.json()
    url = f"/api/patients/{first['id']}"
    assert first["symptom_description"] == "症状记录"
    assert first["emergency_phone"] == "001234567"
    assert [{key: row[key] for key in contacts[0]} for row in first["emergency_contacts"]] == contacts

    response = app_client.patch(url, headers=auth_headers, json={
        "emergency_phone": "007123456", "expected_updated_at": first["updated_at"],
    })
    assert response.status_code == 200
    saved = response.json()
    assert saved["emergency_contacts"][0] == {**first["emergency_contacts"][0], "phone": "007123456"}
    assert saved["emergency_contacts"][1] == first["emergency_contacts"][1]
    assert saved["symptom_description"] == "症状记录"
    for value in (None, [{"name": "Incomplete"}], [contact("Name", "000 ABC")], [contact("Name", "1")], [contact("Name", "++001234567")], [contact("Name", "123456789012345678901")]):
        assert app_client.patch(url, headers=auth_headers, json={"emergency_contacts": value}).status_code == 422

    replacement = [saved["emergency_contacts"][1], contact("Third", "+00 333 33445")]
    response = app_client.patch(url, headers=auth_headers, json={
        "emergency_contacts": replacement, "expected_updated_at": saved["updated_at"],
    })
    assert response.status_code == 200
    replaced = response.json()
    assert replaced["emergency_contact"] == "Two"
    assert replaced["updated_at"] != saved["updated_at"]
    assert replaced["emergency_contacts"][0] == replacement[0]
    assert app_client.patch(url, headers=auth_headers, json={
        "emergency_contacts": [], "expected_updated_at": saved["updated_at"],
    }).status_code == 409
    assert app_client.get(url, headers=auth_headers).json()["emergency_contacts"] == replaced["emergency_contacts"]

    assert app_client.patch(url, json={"emergency_contacts": []}).status_code == 401
    cleared = app_client.patch(url, headers=auth_headers, json={
        "emergency_contacts": [], "symptom_description": None,
    }).json()
    assert cleared["emergency_contacts"] == []
    assert cleared["emergency_contact"] is None and cleared["emergency_phone"] is None
    assert cleared["symptom_description"] is None


def test_partial_legacy_contacts_and_ages_survive_unrelated_updates(app_client, auth_headers, db):
    original_date = date(2020, 2, 29)
    row = Patient(hospital_number="LEGACY", name="Legacy", sex="OTHER", age_years=0,
                  age_recorded_on=original_date)
    db.add(row)
    db.commit()
    url = f"/api/patients/{row.id}"
    original = app_client.patch(url, headers=auth_headers, json={"emergency_phone": "00012"}).json()
    partial = original["emergency_contacts"][0]
    assert partial == {"id": partial["id"], "name": None, "relationship": None, "phone": "00012"}
    response = app_client.patch(url, headers=auth_headers, json={
        "sex": "OTHER", "age_years": 0, "emergency_contacts": [partial, contact("New", "01234567")],
    })
    assert response.status_code == 200
    assert response.json()["age_recorded_on"] == original_date.isoformat()
    assert response.json()["birthday"] is None
    assert response.json()["emergency_contacts"][0] == partial
    for bad in (
        {"sex": "UNKNOWN"}, {"name": None}, {"name": "  "}, {"age_years": 1.0}, {"age_years": 121},
        {"birthday": (date.today() + timedelta(days=1)).isoformat()},
        {"emergency_contacts": [{**partial, "phone": "013"}]},
    ):
        assert app_client.patch(url, headers=auth_headers, json=bad).status_code == 422
    assert app_client.patch(url, headers=auth_headers, json={"sex": "FEMALE"}).json()["sex"] == "FEMALE"


def test_create_web_requires_sex_and_name_but_internal_creation_keeps_unknown(app_client, auth_headers):
    for data in ({"name": "Test"}, {"name": "Test", "sex": "OTHER"},
                 {"name": "   ", "sex": "MALE"}, {"name": "Test", "sex": "MALE", "age_years": 5.0}):
        assert app_client.post("/api/patients", headers=auth_headers, json=data).status_code == 422
    assert PatientCreate(name="Internal").sex == "UNKNOWN"
    assert app_client.post("/api/patients", headers=auth_headers, json={
        "name": "New", "sex": "FEMALE", "age_years": 0,
    }).status_code == 201



def test_legacy_clear_promotes_next_and_unknown_contact_ids_roll_back(
    app_client, auth_headers, patient_payload
):
    rows = [contact("One", "01000000"), contact("Two", "02000000"), contact("Three", "03000000")]
    first = app_client.post("/api/patients", headers=auth_headers, json={
        **patient_payload, "emergency_contacts": rows,
    }).json()
    url = f"/api/patients/{first['id']}"
    result = app_client.patch(url, headers=auth_headers, json={
        "emergency_contact": None, "emergency_phone": None,
    }).json()
    assert result["emergency_contacts"] == first["emergency_contacts"][1:]
    assert (result["emergency_contact"], result["emergency_phone"]) == ("Two", "02000000")

    for invalid in (
        first["emergency_contacts"][:1],
        [result["emergency_contacts"][0]] * 2,
    ):
        response = app_client.patch(url, headers=auth_headers, json={
            "symptom_description": "must roll back", "emergency_contacts": invalid,
            "expected_updated_at": result["updated_at"],
        })
        assert response.status_code == 422
        assert app_client.get(url, headers=auth_headers).json() == result


def test_integration_profile_uses_existing_patient_scope(
    app_client, auth_headers, patient_payload, db, staff_user
):
    created = app_client.post("/api/patients", headers=auth_headers, json={
        **patient_payload, "emergency_contacts": [contact("One", "01234567")],
        "symptom_description": "New observation",
    }).json()
    endpoint = "/api/integration/v1/patient-data"
    params = {"patient_id": created["id"]}
    assert app_client.get(endpoint, params=params).status_code == 401
    allowed = app_client.get(endpoint, headers=auth_headers, params=params)
    assert allowed.status_code == 200
    assert allowed.json()["profile"] == {
        "symptom_description": created["symptom_description"],
        "emergency_contacts": created["emergency_contacts"],
    }
    bootstrap = app_client.get("/api/integration/v1/bootstrap", headers=auth_headers).json()
    assert "emergency_contacts" not in bootstrap["patients"][0]

    db.add(PatientAccessGrant(patient_id=created["id"], staff_user_id=staff_user.id, active=False))
    db.commit()
    assert app_client.get(endpoint, headers=auth_headers, params=params).status_code == 403
    url = f"/api/patients/{created['id']}"
    assert app_client.get(url, headers=auth_headers).status_code == 404
    assert app_client.patch(url, headers=auth_headers, json={"emergency_contacts": []}).status_code == 404



def test_concurrent_contacts_only_patches_have_one_winner(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'contacts.db').as_posix()}")
    try:
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            row = patient_service.create_patient(db, PatientCreate(name="Concurrent"))
            patient_id, version = row.id, row.updated_at

        barrier = Barrier(2, timeout=5)

        def edit(phone):
            with Session(engine) as db:
                patch = PatientUpdate(
                    expected_updated_at=version,
                    emergency_contacts=[contact("Winner", phone)],
                )
                barrier.wait()
                try:
                    saved = patient_service.update_patient(db, patient_id, patch)
                except APIError as error:
                    return error.status_code, phone
                return 200, saved.emergency_phone

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = sorted(pool.map(edit, ("010010001", "+0010020002")))
        assert [status for status, _ in results] == [200, 409]
        with Session(engine) as db:
            saved = patient_service.get_patient(db, patient_id)
            assert saved.updated_at != version
            assert [row.phone for row in saved.emergency_contacts] == [results[0][1]]
            assert saved.emergency_phone == results[0][1]
    finally:
        engine.dispose()
