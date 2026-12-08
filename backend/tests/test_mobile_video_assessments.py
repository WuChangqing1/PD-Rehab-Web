"""Mobile video tasks use the existing Web analyzers, never fabricated outcomes."""
import pytest
from app.db.models import Patient

@pytest.fixture(autouse=True)
def admin(staff_user,db,tmp_path,monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings,'upload_dir',str(tmp_path/'uploads'))
    monkeypatch.setattr(settings,'output_dir',str(tmp_path/'outputs'))
    staff_user.role='ADMIN';db.commit()


def test_video_requires_binding_and_idempotent_upload(app_client,auth_headers,db):
    p=Patient(hospital_number='PVIDEO1',name='Video Test',sex='UNKNOWN')
    db.add(p);db.commit()
    scope={'patient_id':p.id,'device_id':'video-device-123','local_profile_id':'video-profile-123'}
    fields={**scope,'request_id':'request-123','module':'FINGER_TAPPING','hand':'LEFT'}
    root='/api/integration/v1/video-assessments'
    def upload(data=fields):
        return app_client.post(root,headers=auth_headers,data=data,files={'video':('clip.mp4',b'not-a-real-video','video/mp4')})
    assert upload().status_code==403
    assert app_client.post('/api/integration/v1/bindings',headers=auth_headers,json=scope).status_code==200
    first=upload()
    assert first.status_code==202, first.text
    assert first.json()['status']=='PENDING'
    again=upload()
    assert again.status_code==202 and again.json()['id']==first.json()['id']
    assert upload({**fields,'hand':'RIGHT'}).status_code==409
    detail=app_client.get(root+'/'+first.json()['id'],headers=auth_headers)
    assert detail.status_code==200 and 'stored_path' not in detail.json()
    assert app_client.post(root+'/'+first.json()['id']+'/cancel',headers=auth_headers).status_code==200
    assert app_client.get(root+'/'+first.json()['id'],headers=auth_headers).json()['status']=='CANCELLED'


def test_single_hand_app_session_does_not_require_or_fabricate_other_hand(db,staff_user):
    from app.services import assessment_service
    from app.schemas.assessment import AssessmentSessionCreate
    from app.db.models import FingerTappingResult
    p=Patient(hospital_number='PVIDEO2',name='Single Hand Test',sex='UNKNOWN')
    db.add(p);db.commit()
    session=assessment_service.create_session(db,p.id,AssessmentSessionCreate(session_type='FINGER_TAPPING_LEFT'),created_by=staff_user.id)
    db.add(FingerTappingResult(assessment_session_id=session.id,hand='LEFT',input_source='HUMAN_KEYBOARD',feature_schema_version='test-only'))
    db.flush()
    readiness=assessment_service.completion_readiness(db,session)
    assert readiness['can_complete'] is True
    assert [i['key'] for i in readiness['items']]==['finger_tapping_left']
    assessment_service.complete_single_module(db,session)
    assert session.status=='COMPLETED'


def test_real_finger_video_worker_persists_same_web_result(app_client,auth_headers,db,engine,monkeypatch):
    from pathlib import Path
    from sqlalchemy.orm import sessionmaker
    from app.ml.finger_tapping.pipeline import resolve_landmarker_path
    from app.services import mobile_video_jobs as worker
    from app.db.models import MobileVideoAssessment,AssessmentSession
    fixture=Path(__file__).parent/'fixtures/finger_tapping_sample.mp4'
    if not resolve_landmarker_path().is_file():pytest.skip('Real Hand Landmarker not available')
    monkeypatch.setattr(worker,'SessionLocal',sessionmaker(bind=engine,expire_on_commit=False))
    p=Patient(hospital_number='PVIDEO3',name='Pipeline Fixture Test',sex='UNKNOWN')
    db.add(p);db.commit()
    scope={'patient_id':p.id,'device_id':'real-video-device','local_profile_id':'real-video-profile'}
    assert app_client.post('/api/integration/v1/bindings',headers=auth_headers,json=scope).status_code==200
    response=app_client.post('/api/integration/v1/video-assessments',headers=auth_headers,
        data={**scope,'request_id':'real-video-request','module':'FINGER_TAPPING','hand':'RIGHT'},
        files={'video':('fixture.mp4',fixture.read_bytes(),'video/mp4')})
    assert response.status_code==202,response.text
    worker.run(response.json()['id'])
    db.expire_all();job=db.get(MobileVideoAssessment,response.json()['id'])
    assert job.status=='SUCCESS',job.error_code
    session=db.get(AssessmentSession,job.session_id)
    assert session.session_type=='FINGER_TAPPING_RIGHT' and session.status=='COMPLETED'
    result=app_client.get('/api/integration/v1/video-assessments/'+job.id,headers=auth_headers).json()['result']['metrics']
    history=app_client.get('/api/patients/'+p.id+'/finger-tapping-results',headers=auth_headers)
    assert history.status_code==200,history.text
    assert any(item['id']==result['id'] and item['tapping_frequency']==result['tapping_frequency'] for item in history.json())
    assert result['tapping_frequency']>0 and result['severity_score'] is None
    job.status='RUNNING';job.result_json=None;db.commit()
    worker.recover();db.expire_all()
    assert db.get(MobileVideoAssessment,job.id).status=='SUCCESS'


def test_real_pose_video_has_truthful_quality_and_readback(app_client,auth_headers,db,engine,monkeypatch):
    import json,os
    from pathlib import Path
    from sqlalchemy.orm import sessionmaker
    from app.services import mobile_video_jobs as worker
    from app.core.config import settings
    from app.db.models import MobileVideoAssessment,PoseSession
    source=os.environ.get('PD_TEST_POSE_VIDEO');model=os.environ.get('PD_TEST_POSE_MODEL')
    if not source or not model:pytest.skip('Opt-in local pose footage and real model')
    monkeypatch.setattr(settings,'pose_landmarker_path',model)
    monkeypatch.setattr(worker,'SessionLocal',sessionmaker(bind=engine,expire_on_commit=False))
    p=Patient(hospital_number='PVIDEO4',name='Pose Fixture Test',sex='UNKNOWN');db.add(p);db.commit()
    scope={'patient_id':p.id,'device_id':'pose-video-device','local_profile_id':'pose-video-profile'}
    assert app_client.post('/api/integration/v1/bindings',headers=auth_headers,json=scope).status_code==200
    response=app_client.post('/api/integration/v1/video-assessments',headers=auth_headers,
        data={**scope,'request_id':'pose-video-request','module':'POSE','exercise_type':'BALLET_PORT_DE_BRAS','execution_mode':'SEATED'},files={'video':('fixture.mp4',Path(source).read_bytes(),'video/mp4')})
    assert response.status_code==202,response.text
    worker.run(response.json()['id'])
    db.expire_all();job=db.get(MobileVideoAssessment,response.json()['id'])
    assert job.status in ('SUCCESS','FAILED'),job.error_code
    assert job.result_json is not None,job.error_code
    result=json.loads(job.result_json)
    print('POSE_QA_RESULT',json.dumps({'status':job.status,'accepted':result['accepted'],'gate_failures':result.get('gate_failures',[])},ensure_ascii=False))
    assert bool(result['accepted'])==(job.status=='SUCCESS')
    assert result['quality']['app_capture_gate_version']=='app-in-frame-v1'
    if not result['accepted']:
        assert job.error_code=='QUALITY_REJECTED'
        assert result['gate_failures']
    session=db.get(PoseSession,job.session_id)
    assert (session.completed_at is not None)==result['accepted']
    response=app_client.get('/api/pose/sessions/'+session.id,headers=auth_headers)
    assert response.status_code==200
    assert response.json()['raw_metrics_json']==result['metrics']['raw_metrics_json']


def test_patient_can_read_own_metrics_and_video_but_not_foreign(app_client,db):
    from app.api.mobile_auth import _attempts
    from app.db.models import ExternalPracticeRecord
    _attempts.clear()
    accounts=[]
    for name in ('metric_owner_a','metric_owner_b'):
        response=app_client.post('/api/mobile/auth/register',json={'username':name,'password':'test-password-123','display_name':'Access Test','sync_consent_version':'account-sync-v1'})
        assert response.status_code==201,response.text
        accounts.append(response.json())
    owner,other=accounts
    h={'Authorization':'Bearer '+owner['access_token']}
    p=owner['patient']['id']
    scope={'patient_id':p,'device_id':'patient-video-device','local_profile_id':'patient-video-profile'}
    assert app_client.post('/api/integration/v1/bindings',headers=h,json=scope).status_code==200
    response=app_client.post('/api/integration/v1/video-assessments',headers=h,data={**scope,'request_id':'patient-video-request','module':'FINGER_TAPPING','hand':'LEFT'},files={'video':('clip.mp4',b'invalid-fixture','video/mp4')})
    assert response.status_code==202,response.text
    job_id=response.json()['id']
    assert app_client.get('/api/integration/v1/video-assessments/'+job_id,headers=h).status_code==200
    foreign={'Authorization':'Bearer '+other['access_token']}
    assert app_client.get('/api/integration/v1/video-assessments/'+job_id,headers=foreign).status_code in (403,404)
    assert app_client.post('/api/integration/v1/video-assessments/'+job_id+'/cancel',headers=foreign).status_code in (403,404)
    assert app_client.get('/api/integration/v1/metric-series',headers=h,params={'patient_id':p}).status_code==200
    assert app_client.get('/api/integration/v1/metric-series',headers=h,params={'patient_id':other['patient']['id']}).status_code==403
    assert app_client.post('/api/integration/v1/video-assessments/'+job_id+'/cancel',headers=h).status_code==200


def test_restart_nurse_pose_without_ownership_audit_cannot_block_startup(db,engine,staff_user,monkeypatch):
    import json
    from sqlalchemy.orm import sessionmaker
    from app.db.models import MobileVideoAssessment,PoseSession
    from app.services import mobile_video_jobs as worker
    staff_user.role='NURSE'
    p=Patient(hospital_number='PNURSEREC',name='Recovery Test',sex='UNKNOWN');db.add(p);db.flush()
    pose=PoseSession(patient_id=p.id,exercise_type='BALLET_PORT_DE_BRAS',execution_mode='SEATED',difficulty_json=json.dumps({'preserve':'value'}))
    db.add(pose);db.flush()
    job=MobileVideoAssessment(patient_id=p.id,operator_id=staff_user.id,device_id='nurse-device',local_profile_id='nurse-profile',request_id='nurse-request',module='POSE',parameters_json='{}',payload_sha256='0'*64,status='RUNNING',session_id=pose.id)
    db.add(job);db.commit()
    monkeypatch.setattr(worker,'SessionLocal',sessionmaker(bind=engine,expire_on_commit=False))
    worker.recover();db.expire_all()
    assert db.get(MobileVideoAssessment,job.id).status=='FAILED'
    metadata=json.loads(db.get(PoseSession,pose.id).difficulty_json)
    assert metadata['completion_status']=='CANCELLED'
    assert metadata['preserve']=='value'
    worker.recover()
