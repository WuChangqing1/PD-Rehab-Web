"""Fictional local-only browser fixtures; never use this against a production DB."""
import os,sys,json,hashlib
from pathlib import Path
if os.environ.get('APP_ENV')!='test' or 'metric-alignment-browser' not in os.environ.get('DATABASE_URL',''):
    raise SystemExit('Requires an isolated metric-alignment-browser test database')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from app.db.init_db import ensure_schema,ensure_bootstrap_admin
from app.db.session import SessionLocal
from app.db.models import Patient,StaffUser,ExternalPracticeRecord
from sqlalchemy import select
ensure_schema();ensure_bootstrap_admin()
with SessionLocal() as db:
    user=db.scalar(select(StaffUser).where(StaffUser.username==os.environ['BOOTSTRAP_ADMIN_USERNAME']))
    patient=Patient(hospital_number='P-QA-METRICS',name='跨端验收患者',sex='MALE')
    db.add(patient);db.flush()
    for i in range(4):
        summary={'version':'metrics-2.1.0','comparison_key':'qa-identical-conditions','rates':{'primary':{'numerator':i,'denominator':4},'assisted_primary':{'numerator':0,'denominator':0}},
          'completed':4,'planned':4,'active_duration_us':10000000,'sample_counts':{'valid':4,'unassisted':4,'assisted':0},'quality_flags':[],
          'timings':{'samples':4,'sum_us':1000000+i*400000,'median_numerator_us':500000+i*200000,'median_denominator':2,'p95_us':500000,'cv_ppm':None}}
        payload={'record':{'task_id':'M1_ALTERNATE','status':'COMPLETED','result_json':json.dumps(summary)}}
        raw=json.dumps(payload,sort_keys=True)
        db.add(ExternalPracticeRecord(patient_id=patient.id,operator_id=user.id,device_id='qa-device-only',local_profile_id='qa-profile-only',source_record_id=f'qa-session-{i}',record_type='PIANO_SESSION',schema_version='flutter-v4',task_version='task-1',metric_version='metrics-2.1.0',payload_sha256=hashlib.sha256(raw.encode()).hexdigest(),payload_json=raw,captured_at_ms=1796486400000+i*86400000))
    db.commit()
    print(json.dumps({'patient_id':patient.id,'fixture_only':True}))
