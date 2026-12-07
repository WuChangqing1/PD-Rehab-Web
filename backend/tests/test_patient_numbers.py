"""Allocation must use a real multi-connection database, never a process lock."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os,re,subprocess,sys,uuid
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy import create_engine,select,text
from sqlalchemy.orm import Session
from app.db.base import Base,utcnow
from app.db.models import Patient,AssessmentSession
from app.schemas.patient import PatientCreate
from app.services.patient_service import create_patient,soft_delete_patient

def test_automatic_number_api_and_old_clients_remain_compatible(app_client,auth_headers,patient_payload):
    legacy=app_client.post('/api/patients',headers=auth_headers,json=patient_payload).json()
    reply=app_client.post('/api/patients',headers=auth_headers,json={'name':'自动编号（虚拟）','sex':'MALE'})
    assert reply.status_code==201,reply.text
    auto=reply.json();assert re.fullmatch(r'P\d{6,}',auto['hospital_number'])
    assert str(uuid.UUID(auto['id']))==auto['id']
    found=app_client.get('/api/patients',headers=auth_headers,params={'q':auto['hospital_number']}).json()
    assert [r['id'] for r in found['items']]==[auto['id']]
    assert app_client.get('/api/patients/'+legacy['id'],headers=auth_headers).json()['hospital_number']==patient_payload['hospital_number']
    assert app_client.patch('/api/patients/'+auto['id'],headers=auth_headers,json={'hospital_number':'CHANGED'}).status_code==409

def test_concurrent_allocations_skip_collisions_and_never_reuse_deleted_numbers(tmp_path):
    engine=create_engine('sqlite:///'+str(tmp_path/'allocation.db'),connect_args={'check_same_thread':False,'timeout':30})
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        old=create_patient(db,PatientCreate(name='保留旧档案',hospital_number='P000001'))
        old_id=old.id
    def create(index):
        with Session(engine) as db:
            p=create_patient(db,PatientCreate(name=f'虚拟并发{index}'))
            return p.id,p.hospital_number
    with ThreadPoolExecutor(max_workers=8) as pool:
        result=list(pool.map(create,range(24)))
    assert len({n for _,n in result})==24
    assert 'P000001' not in {n for _,n in result}
    with Session(engine) as db:
        soft_delete_patient(db,result[-1][0])
        new=create_patient(db,PatientCreate(name='删除后新增'))
        assert new.hospital_number not in {n for _,n in result}
        assert db.get(Patient,old_id).hospital_number=='P000001'
    engine.dispose()

def test_additive_migration_preserves_identifiers_and_reserves_legacy_high_water(tmp_path):
    backend=Path(__file__).resolve().parents[1];url='sqlite:///'+str(tmp_path/'migration.db')
    env={**os.environ,'DATABASE_URL':url,'APP_ENV':'test','JWT_SECRET':'migration-qa-only'}
    def migrate(revision):
        run=subprocess.run([sys.executable,'-m','alembic','upgrade',revision],cwd=backend,env=env,capture_output=True,text=True)
        assert run.returncode==0,run.stderr
    migrate('h4c6d8e0f2a3')
    engine=create_engine(url)
    with Session(engine) as db:
        # Insert with the legacy column set: Patient now maps columns that this
        # revision predates, so ORM inserts would reference columns that do not
        # exist yet in the old schema.
        identity=str(uuid.uuid4());now=utcnow()
        db.execute(text("INSERT INTO patients (id,hospital_number,name,sex,dominant_hand,affected_side,"
                        "medication_state,is_deleted,created_at,updated_at) VALUES "
                        "(:id,:number,'迁移保留','UNKNOWN','UNKNOWN','UNKNOWN','UNKNOWN',0,:now,:now)"),
                   {'id':identity,'number':'P000042','now':now})
        history=AssessmentSession(patient_id=identity,session_type='FINGER_TAPPING_ONLY',status='COMPLETED');db.add(history);db.commit();history_id=history.id
    migrate('head')
    engine.dispose()  # drop pooled connections that cached the pre-upgrade schema
    with Session(engine) as db:
        assert db.get(Patient,identity).hospital_number=='P000042'
        assert db.get(AssessmentSession,history_id).patient_id==identity
        new=create_patient(db,PatientCreate(name='新分配'))
        assert int(new.hospital_number[1:])>42
        new_id=new.id;new_number=new.hospital_number
    rollback=subprocess.run([sys.executable,'-m','alembic','downgrade','h4c6d8e0f2a3'],cwd=backend,env=env,capture_output=True,text=True)
    assert rollback.returncode==0,rollback.stderr
    import sqlite3
    with sqlite3.connect(tmp_path/'migration.db') as db:
        assert db.execute('SELECT hospital_number FROM patients WHERE id=?',(new_id,)).fetchone()[0]==new_number
        assert db.execute('SELECT patient_id FROM assessment_sessions WHERE id=?',(history_id,)).fetchone()[0]==identity
    migrate('head')
    engine.dispose()

def test_allocator_ddl_uses_database_native_identity_for_sqlite_and_mysql():
    from sqlalchemy.schema import CreateTable
    from sqlalchemy.dialects import mysql,sqlite
    from app.db.models.patient_number import PatientNumberAllocation
    assert 'AUTOINCREMENT' in str(CreateTable(PatientNumberAllocation.__table__).compile(dialect=sqlite.dialect()))
    assert 'AUTO_INCREMENT' in str(CreateTable(PatientNumberAllocation.__table__).compile(dialect=mysql.dialect()))

def test_unrelated_integrity_failure_is_not_retried_forever(monkeypatch):
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.execute(text("CREATE TRIGGER reject_patient BEFORE INSERT ON patients BEGIN SELECT RAISE(ABORT, 'unrelated constraint'); END"))
        db.commit()
        original=db.flush
        attempts=0
        def bounded_flush(*args,**kwargs):
            nonlocal attempts
            attempts+=1
            assert attempts<8,'Unrelated integrity failure was retried'
            return original(*args,**kwargs)
        monkeypatch.setattr(db,'flush',bounded_flush)
        with pytest.raises(IntegrityError):
            create_patient(db,PatientCreate(name='约束失败（虚拟）'))
        db.rollback()
        assert db.execute(select(Patient.id)).first() is None
    engine.dispose()
