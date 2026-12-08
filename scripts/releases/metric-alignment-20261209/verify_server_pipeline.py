"""Private, disposable server-side pipeline smoke; refuses production database."""
import hashlib,json,os,shutil,sys
from pathlib import Path
from sqlalchemy import select
from app.core.config import settings
from app.db.session import SessionLocal,DATABASE_URL
from app.db.models import Patient,StaffUser,DevicePatientLink,MobileVideoAssessment,AssessmentSession,PoseSession,FingerTappingResult
from app.services import mobile_video_jobs as worker

assert settings.app_env=='test'
assert DATABASE_URL.startswith('sqlite:///')
database=Path(DATABASE_URL.removeprefix('sqlite:///')).resolve()
assert database.name=='pipeline-qa.db' and 'metric-alignment-20261209' in str(database)
assert database!=Path('/opt/pd-rehab/data/pd.db')
settings.ensure_directories()
root=settings.upload_path/'mobile-assessments';root.mkdir(parents=True,exist_ok=True)
with SessionLocal() as db:
    actor=StaffUser(username='isolated-release-qa',password_hash='not-a-login-credential',display_name='Release QA',role='ADMIN',is_active=True)
    person=Patient(hospital_number='P-ISOLATED-RELEASE',name='Isolated Release QA',sex='MALE')
    db.add_all([actor,person]);db.flush()
    db.add(DevicePatientLink(device_id='release-qa-device',local_profile_id='release-qa-profile',patient_id=person.id,bound_by=actor.id,active=True));db.commit()
    def job(module,source,params,request):
        dest=root/(request+'.mp4');shutil.copyfile(source,dest)
        row=MobileVideoAssessment(patient_id=person.id,operator_id=actor.id,device_id='release-qa-device',local_profile_id='release-qa-profile',request_id=request,module=module,parameters_json=json.dumps(params),payload_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),stored_path=str(dest.relative_to(settings.upload_path)),status='PENDING')
        db.add(row);db.commit();return row.id
    finger_id=job('FINGER_TAPPING',Path(sys.argv[1]),{'hand':'RIGHT'},'release-finger')
    worker.run(finger_id);db.expire_all()
    finger=db.get(MobileVideoAssessment,finger_id)
    assert finger.status=='SUCCESS',finger.error_code
    session=db.get(AssessmentSession,finger.session_id)
    assert session.session_type=='FINGER_TAPPING_RIGHT' and session.status=='COMPLETED'
    response=json.loads(finger.result_json)['metrics']
    stored=db.scalar(select(FingerTappingResult).where(FingerTappingResult.assessment_session_id==session.id))
    assert response['tapping_frequency']==stored.tapping_frequency and stored.tapping_frequency>0
    assert response['severity_score'] is None
    pose_id=job('POSE',Path(sys.argv[2]),{'exercise_type':'BALLET_PORT_DE_BRAS','execution_mode':'SEATED'},'release-pose')
    worker.run(pose_id);db.expire_all()
    pose=db.get(MobileVideoAssessment,pose_id)
    assert pose.status=='FAILED' and pose.error_code=='QUALITY_REJECTED'
    assert 'APP_BODY_OUT_OF_FRAME' in json.loads(pose.result_json)['gate_failures']
    actor.role='NURSE'
    unfinished=PoseSession(patient_id=person.id,exercise_type='BALLET_PORT_DE_BRAS',execution_mode='SEATED',difficulty_json='{}')
    db.add(unfinished);db.flush()
    interrupted=MobileVideoAssessment(patient_id=person.id,operator_id=actor.id,device_id='release-qa-device',local_profile_id='release-qa-profile',request_id='release-recovery',module='POSE',parameters_json='{}',payload_sha256='0'*64,status='RUNNING',session_id=unfinished.id)
    db.add(interrupted);db.commit()
    worker.recover();db.expire_all()
    assert db.get(MobileVideoAssessment,interrupted.id).status=='FAILED'
    assert json.loads(db.get(PoseSession,unfinished.id).difficulty_json)['completion_status']=='CANCELLED'
print('PIPELINE_QA_RESULT '+json.dumps({'real_finger_inference':True,'single_hand_completed':True,'stored_values_match':True,'cropped_pose_rejected':True,'nurse_crash_recovery':True,'isolated_database':True}))
