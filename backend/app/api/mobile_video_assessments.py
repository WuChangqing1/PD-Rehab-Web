"""Bound App video uploads and durable result readback using existing analyzers."""
from typing import Literal
import hashlib, json, uuid
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, Query
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.core.errors import APIError, conflict, not_found
from app.db.base import utcnow
from app.db.models import MobileVideoAssessment, StaffUser
from app.services import integration_access as access

router=APIRouter(prefix='/integration/v1/video-assessments',tags=['Mobile video assessments'])


def output(row):
    return dict(id=row.id,patient_id=row.patient_id,module=row.module,status=row.status,
        parameters=json.loads(row.parameters_json),session_id=row.session_id,
        result=json.loads(row.result_json) if row.result_json else None,error_code=row.error_code,
        created_at=row.created_at,updated_at=row.updated_at)


def authorized(db,job_id,user,*,write=False):
    row=db.get(MobileVideoAssessment,job_id)
    if row is None:raise not_found('视频评估任务不存在。')
    access.patient(db,row.patient_id,user)
    if write and row.operator_id!=user.id and user.role!='ADMIN':
        raise APIError(403,'FORBIDDEN','只能操作本人提交的视频任务。')
    return row


def erase(row):
    if row.stored_path:
        path=(settings.upload_path/row.stored_path).resolve()
        root=(settings.upload_path/'mobile-assessments').resolve()
        if path.is_relative_to(root):path.unlink(missing_ok=True)
        row.stored_path=None


@router.get('')
def list_tasks(patient_id:str,db:DbSession,user:CurrentUser,limit:int=Query(30,ge=1,le=100)):
    access.patient(db,patient_id,user)
    return {'items':[output(row) for row in db.scalars(select(MobileVideoAssessment).where(MobileVideoAssessment.patient_id==patient_id).order_by(MobileVideoAssessment.created_at.desc()).limit(limit))]}


@router.post('',status_code=202)
async def submit(db:DbSession,user:CurrentUser,patient_id:str=Form(...,min_length=36,max_length=36),
    device_id:str=Form(...,min_length=8,max_length=100),local_profile_id:str=Form(...,min_length=8,max_length=100),
    request_id:str=Form(...,min_length=8,max_length=100),module:Literal['FINGER_TAPPING','POSE']=Form(...),
    hand:Literal['LEFT','RIGHT']|None=Form(None),exercise_type:str|None=Form(None),
    execution_mode:Literal['SEATED','STANDING_SUPPORTED']=Form('SEATED'),video:UploadFile=File(...)):
    access.bound(db,device_id,local_profile_id,patient_id,user)
    if module=='FINGER_TAPPING' and hand is None:
        raise APIError(422,'VALIDATION_ERROR','请选择左手或右手。')
    if module=='POSE':
        from app.schemas.pose import PoseSessionCreate
        from pydantic import ValidationError
        try:PoseSessionCreate(exercise_type=exercise_type,execution_mode=execution_mode)
        except ValidationError:raise APIError(422,'VALIDATION_ERROR','请选择有效的动作和完成方式。')
        from app.ml.pose.exercises import get_exercise
        exercise=get_exercise(exercise_type)
        if not exercise or execution_mode not in exercise.supported_modes:
            raise APIError(422,'VALIDATION_ERROR','此动作不支持选定的完成方式。')
    parameters=json.dumps({'hand':hand if module=='FINGER_TAPPING' else None,
        'exercise_type':exercise_type if module=='POSE' else None,'execution_mode':execution_mode if module=='POSE' else None},sort_keys=True)
    suffix=Path(video.filename or '').suffix.lower()
    if suffix not in ('.mp4','.mov','.webm'):
        raise APIError(422,'VALIDATION_ERROR','请选择 MP4、MOV 或 WebM 视频。')
    root=(settings.upload_path/'mobile-assessments').resolve();root.mkdir(parents=True,exist_ok=True)
    dest=root/(str(uuid.uuid4())+suffix)
    digest=hashlib.sha256();size=0
    try:
        with dest.open('xb') as stream:
            dest.chmod(0o600)
            while chunk:=await video.read(1024*1024):
                size+=len(chunk)
                if size>min(settings.max_upload_size_mb,50)*1024*1024:
                    raise APIError(413,'UPLOAD_TOO_LARGE','视频超过上传限制。')
                digest.update(chunk);stream.write(chunk)
        if not size:raise APIError(422,'VALIDATION_ERROR','视频为空。')
        identity=select(MobileVideoAssessment).where(MobileVideoAssessment.device_id==device_id,MobileVideoAssessment.request_id==request_id)
        from app.services.active_training_service import lock_patient
        lock_patient(db,patient_id)
        existing=db.scalar(identity)
        if existing:
            if (existing.patient_id,existing.operator_id,existing.local_profile_id,existing.module,existing.parameters_json,existing.payload_sha256)!=(patient_id,user.id,local_profile_id,module,parameters,digest.hexdigest()):
                raise conflict('请求编号已用于不同视频或参数，请创建新任务。')
            return output(existing)
        # Bound pending work per patient prevents an offline replay from filling disk.
        pending=db.scalar(select(MobileVideoAssessment.id).where(MobileVideoAssessment.patient_id==patient_id,MobileVideoAssessment.status.in_(['PENDING','RUNNING'])).limit(1))
        if pending:raise conflict('该患者已有等待或正在分析的视频，请完成或取消后重试。')
        row=MobileVideoAssessment(patient_id=patient_id,operator_id=user.id,device_id=device_id,
            local_profile_id=local_profile_id,request_id=request_id,module=module,parameters_json=parameters,
            payload_sha256=digest.hexdigest(),stored_path=str(dest.relative_to(settings.upload_path.resolve())),status='PENDING')
        db.add(row)
        try:db.commit()
        except IntegrityError:
            db.rollback();raise conflict('任务已提交，请刷新任务列表。')
        db.refresh(row)
        dest=None
        return output(row)
    finally:
        if dest:dest.unlink(missing_ok=True)
        await video.close()


@router.get('/{job_id}')
def detail(job_id:str,db:DbSession,user:CurrentUser):
    return output(authorized(db,job_id,user))


@router.post('/{job_id}/cancel')
def cancel(job_id:str,db:DbSession,user:CurrentUser):
    row=authorized(db,job_id,user,write=True)
    if row.status=='CANCELLED':return output(row)
    changed=db.execute(update(MobileVideoAssessment).where(MobileVideoAssessment.id==job_id,MobileVideoAssessment.status=='PENDING').values(status='CANCELLED',updated_at=utcnow()))
    if changed.rowcount!=1:
        db.rollback();raise conflict('任务已开始处理或已结束，不能取消。结果会保留在历史记录中。')
    db.refresh(row);erase(row);db.commit();db.refresh(row)
    return output(row)
