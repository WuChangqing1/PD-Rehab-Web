"""Readonly external activity summaries for the existing follow-up feed."""
import json
from datetime import datetime,timezone
from sqlalchemy import select,or_,and_
from app.db.models import ExternalPracticeRecord,MobileVideoAssessment,MobileFaceJob
from app.services.mobile_metric_service import normalize_record

KINDS={'PIANO_SESSION':'piano','PIECE_PERFORMANCE':'guided','DANCE_SESSION':'dance'}
MAX_MS=253402300799999

def external_activities(db,patient_id,start,end):
    start_ms=int(start.replace(tzinfo=timezone.utc).timestamp()*1000)
    end_ms=int(end.replace(tzinfo=timezone.utc).timestamp()*1000)
    invalid=or_(ExternalPracticeRecord.captured_at_ms.is_(None),ExternalPracticeRecord.captured_at_ms<0,ExternalPracticeRecord.captured_at_ms>MAX_MS)
    query=select(ExternalPracticeRecord).where(ExternalPracticeRecord.patient_id==patient_id,
        ExternalPracticeRecord.record_type!='TRAINING_PLAN',or_(and_(ExternalPracticeRecord.captured_at_ms>=start_ms,ExternalPracticeRecord.captured_at_ms<end_ms),and_(invalid,ExternalPracticeRecord.created_at>=start,ExternalPracticeRecord.created_at<end))).order_by(ExternalPracticeRecord.captured_at_ms.desc(),ExternalPracticeRecord.id)
    output=[]
    for row in db.scalars(query.execution_options(yield_per=50)):
        try:payload=json.loads(row.payload_json)
        except (TypeError,ValueError):payload={}
        record=payload.get('record',{}) if isinstance(payload,dict) else {}
        record=record if isinstance(record,dict) else {}
        status=record.get('status');status=status if isinstance(status,str) and len(status)<=80 else 'UNKNOWN'
        at=datetime.fromtimestamp(row.captured_at_ms/1000,timezone.utc).isoformat() if type(row.captured_at_ms) is int and 0<=row.captured_at_ms<=MAX_MS else None
        category=KINDS.get(row.record_type,'other')
        metrics=normalize_record(row) if category!='other' else None
        task=record.get('task_id');task=task if isinstance(task,str) and len(task)<=100 else None
        output.append(dict(id=row.id,source_record_id=row.source_record_id,record_type=row.record_type,
            category=category,status=status,completed=category!='other' and status=='COMPLETED',at=at,
            received_at=row.created_at,source=row.origin,task_id=task,metric_record=metrics))
    return output


def app_session_ids(db,patient_id):
    # Clinical sessions are the activity, not a second copy of their upload job.
    video=db.scalars(select(MobileVideoAssessment.session_id).where(MobileVideoAssessment.patient_id==patient_id,MobileVideoAssessment.status=='SUCCESS',MobileVideoAssessment.session_id.is_not(None)))
    face=db.scalars(select(MobileFaceJob.assessment_session_id).where(MobileFaceJob.patient_id==patient_id,MobileFaceJob.assessment_session_id.is_not(None)))
    return sorted(set(video)|set(face))
