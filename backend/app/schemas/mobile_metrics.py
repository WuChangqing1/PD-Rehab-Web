"""Versioned read-only wire contract for native App metrics."""
from typing import Literal
from pydantic import BaseModel,ConfigDict

class MobileMetric(BaseModel):
    model_config=ConfigDict(allow_inf_nan=False)
    key:str
    value:float|None
    unit:Literal['ratio','ms','sec','count','number']
    availability:str
    numerator:int|None=None
    denominator:int|None=None
    definition:str
    sample_count:int|None=None
    missing_reason:str|None=None

class MobileTracePoint(BaseModel):
    offset_ms:float
    value:float

class MobileTrace(BaseModel):
    key:str
    unit:str
    points:list[MobileTracePoint]

class MobileMetricEnvelope(BaseModel):
    patient_id:str|None=None
    source_record_id:str|None=None
    received_at:str|None=None
    source:str
    record_id:str
    record_type:str
    task_id:str|None
    captured_at_ms:int|None
    definition_version:str
    schema_version:str
    task_version:str|None
    metric_version:str|None
    availability:str
    comparison_group:str|None
    comparison_reason:str|None
    quality_flags:list[str]
    metrics:list[MobileMetric]
    traces:list[MobileTrace]=[]

class MobileMetricSeries(BaseModel):
    items:list[MobileMetricEnvelope]
    next_offset:int|None
    definition_version:str
