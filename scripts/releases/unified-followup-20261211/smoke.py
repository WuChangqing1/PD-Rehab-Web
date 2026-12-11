"""Candidate-only smoke; creates no production records and loads no model weights."""
import os,json
from pathlib import Path
from datetime import date,datetime,timezone
from app.db.session import SessionLocal,engine
from app.db.base import Base
from app.db.models import Patient,StaffUser,ExternalPracticeRecord
from app.services.followup_service import activity_feed
assert os.environ['APP_ENV']=='test' and 'unified-followup-20261211-r1/qa' in os.environ['DATABASE_URL']
Base.metadata.create_all(engine)
with SessionLocal() as db:
 user=StaffUser(username='isolated-unified-smoke',display_name='QA',password_hash='not-a-login-secret',role='ADMIN');patient=Patient(hospital_number='P-UNIFIED-ISOLATED',name='Fictional release fixture',sex='MALE');db.add_all([user,patient]);db.flush()
 for i,status in enumerate(['COMPLETED','EXITED']):
  db.add(ExternalPracticeRecord(patient_id=patient.id,operator_id=user.id,device_id='isolated-device',local_profile_id='isolated-profile',source_record_id=str(i),record_type='PIANO_SESSION',schema_version='flutter-v4',task_version='task-1',metric_version='metrics-2.1.0',captured_at_ms=int(datetime(2026,12,11,tzinfo=timezone.utc).timestamp()*1000),payload_sha256='0'*64,payload_json=json.dumps({'record':{'task_id':'M1_ALTERNATE','status':status,'result_json':json.dumps({'rates':{'primary':{'numerator':0,'denominator':4}}})}})))
 db.commit();result=activity_feed(db,patient.id,user.id,date(2026,12,11),date(2026,12,11),480)
 assert len(result.external)==2 and sum(r.completed for r in result.external)==1
 assert result.external[0].metric_record.metrics[0].value==0
print('ISOLATED_UNIFIED_SMOKE_OK')
