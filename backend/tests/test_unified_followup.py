import json
from datetime import datetime,timezone
from app.db.models import ExternalPracticeRecord,MobileVideoAssessment,AssessmentSession
from app.db.models import Patient,PatientAccessGrant,StaffUser
from sqlalchemy import select

def add_patient(db,number='unified-patient'):
    p=Patient(hospital_number=number,name='Unified fixture',sex='MALE');db.add(p);db.flush()
    actor=db.scalar(select(StaffUser).where(StaffUser.username=='testdoctor'))
    db.add(PatientAccessGrant(patient_id=p.id,staff_user_id=actor.id,active=True));db.flush();return p


def external(db,person,actor,source,kind='PIANO_SESSION',status='COMPLETED',at=None,version='metrics-2.1.0'):
    row=ExternalPracticeRecord(patient_id=person.id,operator_id=actor.id,device_id='unified-device',local_profile_id='unified-profile',source_record_id=source,record_type=kind,schema_version='flutter-v4',task_version='task-1',metric_version=version,captured_at_ms=at,created_at=datetime(2026,12,10),payload_sha256='1'*64,payload_json=json.dumps({'record':{'task_id':'M1_ALTERNATE','status':status,'result_json':json.dumps({'comparison_key':'same','rates':{'primary':{'numerator':0,'denominator':4}}})}}))
    db.add(row);return row


def test_unified_feed_keeps_all_records_status_and_original_payload(app_client,auth_headers,db,staff_user):
    p=add_patient(db);other=add_patient(db,'unified-other')
    at=int(datetime(2026,12,9,16,tzinfo=timezone.utc).timestamp()*1000)
    for i in range(501):external(db,p,staff_user,str(i),at=at)
    external(db,p,staff_user,'incomplete',status='EXITED',at=at)
    external(db,p,staff_user,'plan-event',kind='TRAINING_PLAN_EVENT',at=at)
    unknown=external(db,p,staff_user,'new-version',version='metrics-future',at=at)
    external(db,p,staff_user,'undated')
    external(db,p,staff_user,'before',at=at-1)
    external(db,p,staff_user,'after',at=at+86400000)
    external(db,other,staff_user,'other',at=at)
    db.commit();original=unknown.payload_json
    url=f'/api/patients/{p.id}/follow-up?start_date=2026-12-10&end_date=2026-12-10'
    data=app_client.get(url,headers=auth_headers).json()
    rows=data['external'];assert len(rows)==505
    by={r['source_record_id']:r for r in rows}
    assert by['0']['completed'] is True and by['incomplete']['completed'] is False
    assert by['plan-event']['category']=='other' and by['plan-event']['completed'] is False
    assert by['new-version']['metric_record']['availability']=='UNSUPPORTED_VERSION'
    assert by['undated']['at'] is None
    assert by['0']['metric_record']['metrics'][0]['value']==0
    assert 'payload_json' not in str(rows) and 'children' not in str(rows)
    db.refresh(unknown);assert unknown.payload_json==original
    assert app_client.get(url).status_code==401


def test_app_video_native_session_not_duplicated_as_activity(app_client,auth_headers,db,staff_user):
    p=add_patient(db);db.flush()
    session=AssessmentSession(patient_id=p.id,session_type='FINGER_TAPPING_RIGHT',status='COMPLETED',started_at=datetime(2026,12,10),completed_at=datetime(2026,12,10))
    db.add(session);db.flush()
    db.add(MobileVideoAssessment(patient_id=p.id,operator_id=staff_user.id,device_id='unified-device',local_profile_id='unified-profile',request_id='video1',module='FINGER_TAPPING',parameters_json='{}',payload_sha256='0'*64,status='SUCCESS',session_id=session.id));db.commit()
    data=app_client.get(f'/api/patients/{p.id}/follow-up?start_date=2026-12-10&end_date=2026-12-10',headers=auth_headers).json()
    assert len(data['assessments'])==1 and data['external']==[]
    assert data['app_session_ids']==[session.id]
