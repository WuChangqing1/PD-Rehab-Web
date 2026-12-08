"""Serial worker hook for mobile finger/pose uploads; original analyzers own metrics."""
import json
from sqlalchemy import select,update
from app.core.errors import APIError
from app.db.base import utcnow
from app.db.models import MobileVideoAssessment, StaffUser, AssessmentSession, PoseSession
from app.db.session import SessionLocal
from app.services import integration_access as access
from app.api.mobile_video_assessments import erase


def _cleanup_incomplete(db,row):
    if not row.session_id:return
    if row.module=='FINGER_TAPPING':
        from app.services.assessment_service import delete_session
        session=db.get(AssessmentSession,row.session_id)
        if session and session.status!='COMPLETED':
            delete_session(db,session.id,row.patient_id)
            row.session_id=None
    else:
        from app.services.active_training_service import metadata
        session=db.get(PoseSession,row.session_id)
        if session and session.patient_id==row.patient_id and session.completed_at is None:
            # This private task linkage is the ownership proof even when a crash
            # preceded the public training-owner audit. Never bypass public ACLs.
            data={**metadata(session.difficulty_json),'completion_status':'CANCELLED',
                'cancelled_at':utcnow().isoformat(),'cancel_reason':'APP_VIDEO_TASK_INTERRUPTED'}
            db.execute(update(PoseSession).where(PoseSession.id==session.id,
                PoseSession.patient_id==row.patient_id,PoseSession.completed_at.is_(None))
                .values(difficulty_json=json.dumps(data,ensure_ascii=False)))


def recover(session_factory=None):
    with (session_factory or SessionLocal)() as db:
        rows=db.scalars(select(MobileVideoAssessment).where(MobileVideoAssessment.status=='RUNNING')).all()
        for row in rows:
            # A crash after clinical commit must retain and expose that result.
            if row.session_id and row.module=='FINGER_TAPPING':
                from app.db.models import FingerTappingResult
                from app.schemas.assessment import FingerTappingResultRead
                result=db.scalar(select(FingerTappingResult).where(FingerTappingResult.assessment_session_id==row.session_id))
                if result:
                    row.result_json=json.dumps({'accepted':True,'metrics':FingerTappingResultRead.model_validate(result).model_dump(mode='json')})
                    row.status='SUCCESS';erase(row);continue
            elif row.session_id and row.module=='POSE':
                from app.schemas.pose import PoseSessionRead
                result=db.get(PoseSession,row.session_id)
                if result and result.completed_at:
                    row.result_json=json.dumps({'accepted':True,'metrics':PoseSessionRead.model_validate(result).model_dump(mode='json')})
                    row.status='SUCCESS';erase(row);continue
            row.status='FAILED';row.error_code='TASK_INTERRUPTED'
            _cleanup_incomplete(db,row);erase(row)
        db.commit()


def run(job_id):
    with SessionLocal() as db:
        changed=db.execute(update(MobileVideoAssessment).where(MobileVideoAssessment.id==job_id,MobileVideoAssessment.status=='PENDING').values(status='RUNNING',updated_at=utcnow()))
        if changed.rowcount!=1:db.rollback();return
        db.commit();row=db.get(MobileVideoAssessment,job_id)
        try:
            user=db.get(StaffUser,row.operator_id)
            if not user or not user.is_active:raise APIError(403,'FORBIDDEN','账号不可用。')
            access.bound(db,row.device_id,row.local_profile_id,row.patient_id,user)
            from app.core.config import settings
            path=(settings.upload_path/(row.stored_path or '')).resolve()
            if not path.is_relative_to((settings.upload_path/'mobile-assessments').resolve()) or not path.is_file():
                raise APIError(404,'VIDEO_MISSING','视频已失效。')
            params=json.loads(row.parameters_json)
            from app.services import audit_service
            if row.module=='FINGER_TAPPING':
                from app.services import assessment_service as service
                from app.schemas.assessment import AssessmentSessionCreate,FingerTappingAnalyzeRequest,FingerTappingResultRead
                session=service.create_session(db,row.patient_id,AssessmentSessionCreate(session_type='FINGER_TAPPING_'+params['hand']),created_by=user.id)
                row.session_id=session.id;db.commit()
                job,media,result=service.analyze_finger_tapping(db,session.id,patient_id=row.patient_id,
                    original_filename='mobile'+path.suffix,content=path.read_bytes(),
                    payload=FingerTappingAnalyzeRequest(hand=params['hand'],input_source='HUMAN_KEYBOARD'),created_by=user.id)
                if result is None:
                    error=(job.error or {}).get('error',{})
                    row.result_json=json.dumps({'accepted':False,'quality':error.get('detail'),'message':error.get('message','视频未通过检查。')},ensure_ascii=False)
                    raise APIError(422,str(error.get('code','QUALITY_REJECTED')),'视频未通过检查。')
                result_data={'accepted':True,'metrics':FingerTappingResultRead.model_validate(result).model_dump(mode='json')}
            else:
                from app.services import pose_service as service
                from app.schemas.pose import PoseSessionCreate,PoseSessionRead
                session=service.create_session(db,row.patient_id,PoseSessionCreate(exercise_type=params['exercise_type'],execution_mode=params['execution_mode'],input_source='HUMAN_KEYBOARD',difficulty={'app_capture_require_in_frame':True}))
                row.session_id=session.id;db.commit()
                audit_service.record(db,staff_user_id=user.id,action='POSE_SESSION_START',entity_type='pose_session',entity_id=session.id,detail={'source':'APP_VIDEO'})
                session,outcome,media=service.analyze_pose_video(db,session.id,patient_id=row.patient_id,original_filename='mobile'+path.suffix,content=path.read_bytes(),mime_type={'.mp4':'video/mp4','.mov':'video/quicktime','.webm':'video/webm'}[path.suffix])
                result_data={'accepted':outcome.accepted,'metrics':PoseSessionRead.model_validate(session).model_dump(mode='json'),
                    'quality':outcome.quality,'gate_failures':outcome.gate_failures,'warnings':outcome.warnings}
                if not outcome.accepted:
                    row.result_json=json.dumps(result_data,ensure_ascii=False)
                    raise APIError(422,'QUALITY_REJECTED','视频未通过检查。')
            db.expire_all()
            user=db.get(StaffUser,row.operator_id,populate_existing=True)
            if not user or not user.is_active:raise APIError(403,'FORBIDDEN','账号不可用。')
            access.bound(db,row.device_id,row.local_profile_id,row.patient_id,user)
            row.result_json=json.dumps(result_data,ensure_ascii=False,allow_nan=False)
            row.status='SUCCESS';row.error_code=None
            audit_service.record(db,staff_user_id=user.id,action='APP_VIDEO_ASSESSMENT_COMPLETE',entity_type='mobile_video_assessment',entity_id=row.id,detail={'module':row.module,'session_id':row.session_id})
            erase(row);db.commit()
        except Exception as error:
            # Keep QC details committed before rolling back any failed SQL transaction.
            quality_result=row.result_json if db.is_active else None
            db.rollback();row=db.get(MobileVideoAssessment,job_id)
            if row:
                row.status='FAILED';row.error_code=str(getattr(error,'code','INFERENCE_FAILED'))[:80]
                if quality_result:row.result_json=quality_result
                _cleanup_incomplete(db,row);erase(row);db.commit()


def process_next():
    with SessionLocal() as db:
        ident=db.scalar(select(MobileVideoAssessment.id).where(MobileVideoAssessment.status=='PENDING').order_by(MobileVideoAssessment.created_at,MobileVideoAssessment.id).limit(1))
    if ident:run(ident)
    return bool(ident)
