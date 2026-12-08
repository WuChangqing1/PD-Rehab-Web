import json
from types import SimpleNamespace
from app.services.mobile_metric_service import normalize_record


def row(summary):
    return SimpleNamespace(id='test', record_type='PIANO_SESSION', task_version='task-1',
        metric_version='metrics-2.1.0', schema_version='flutter-v4', captured_at_ms=1,
        payload_json=json.dumps({'record': {'task_id':'M1_ALTERNATE', 'status':'COMPLETED',
            'result_json':json.dumps(summary)}}))


def test_rates_preserve_zero_and_missing_denominator():
    result = normalize_record(row({'rates':{'primary':{'numerator':0,'denominator':4},
        'assisted_primary':{'numerator':0,'denominator':0}}}))
    metrics = {m['key']:m for m in result['metrics']}
    assert metrics['rates.primary']['value'] == 0
    assert metrics['rates.assisted_primary']['value'] is None
    assert metrics['rates.assisted_primary']['availability'] == 'NO_SAMPLES'
    assert result['comparison_group'] is None


def test_timing_units_and_versions_not_web_population_cv():
    result = normalize_record(row({'comparison_key':'abc', 'timings':{
        'samples':2,'sum_us':3000,'median_numerator_us':3000,'median_denominator':2,
        'p95_us':2000,'cv_ppm':None}}))
    metrics = {m['key']:m for m in result['metrics']}
    assert metrics['timings.mean']['value'] == 1.5
    assert metrics['timings.median']['value'] == 1.5
    assert metrics['timings.p95']['value'] == 2
    assert metrics['timings.cv']['value'] is None
    assert result['comparison_group']
    assert result['definition_version'] == 'app-native-adapter-v1'


def test_malformed_history_does_not_fabricate_metrics():
    record = row({})
    record.payload_json = '{bad'
    result = normalize_record(record)
    assert result['metrics'] == []
    assert result['availability'] == 'INVALID_PAYLOAD'


def test_metric_read_endpoint_patient_scope_and_immutability(app_client, auth_headers, db):
    from app.db.models import Patient, ExternalPracticeRecord
    p = Patient(hospital_number='PMETRIC1',name='Metric Test',sex='UNKNOWN')
    other = Patient(hospital_number='PMETRIC2',name='Other Test',sex='UNKNOWN')
    db.add_all([p,other]);db.commit()
    record = ExternalPracticeRecord(patient_id=p.id, operator_id=None,device_id='metric-device',
        local_profile_id='metric-profile', source_record_id='metric-1',record_type='PIANO_SESSION',
        schema_version='flutter-v4',task_version='task-1',metric_version='metrics-2.1.0', payload_sha256='0'*64, payload_json=row({'completed':0}).payload_json)
    # Operator is required by the original immutable record schema.
    from app.db.models import StaffUser
    record.operator_id = db.query(StaffUser).first().id
    db.add(record);db.commit()
    root='/api/integration/v1'
    assert app_client.get(root+'/metric-series',params={'patient_id':p.id}).status_code == 401
    response=app_client.get(root+f'/records/{record.id}/metrics',headers=auth_headers,params={'patient_id':p.id})
    assert response.status_code == 200, response.text
    assert response.json()['metrics'][0]['value'] == 0
    assert app_client.get(root+f'/records/{record.id}/metrics',headers=auth_headers,params={'patient_id':other.id}).status_code == 404
    series=app_client.get(root+'/metric-series',headers=auth_headers,params={'patient_id':p.id,'limit':1})
    assert series.status_code == 200, series.text
    assert len(series.json()['items']) == 1
    db.refresh(record)
    assert record.payload_sha256 == '0'*64


def test_piece_and_dance_keep_different_meanings():
    piece=row({'total_notes':4,'matched_notes':[0,2],'wrong_presses':1,'tempo_bpm':60,'duration_us':2000000})
    piece.record_type='PIECE_PERFORMANCE'
    result={m['key']:m for m in normalize_record(piece)['metrics']}
    assert result['piece.match_ratio']['value'] == .5
    dance=row({'active_ms':12000,'covered_ms':8000,'parts':[{'part_id':'a','active_ms':12000,'covered_ms':8000,'duration_ms':10000,'position_ms':9000,'reached_end':False}]})
    dance.record_type='DANCE_SESSION'
    result={m['key']:m for m in normalize_record(dance)['metrics']}
    assert result['dance.playback_duration']['value'] == 12
    assert result['dance.coverage_duration']['value'] == 8
    assert result['dance.coverage_ratio']['value'] == .8
    assert not any('pose' in key for key in result)


def test_invalid_quality_flags_is_readable_not_server_error():
    assert normalize_record(row({'quality_flags':None}))['quality_flags'] == []


def test_common_population_statistics_reuse_web_formula_and_raw_samples():
    import math
    from app.services.mobile_metric_service import common_timing
    result=common_timing([1000,2000,3000])
    assert result['mean_ms'] == 2
    assert math.isclose(result['std_ms'], math.sqrt(2/3))
    assert math.isclose(result['cv'], math.sqrt(2/3)/2)
    assert common_timing([])['mean_ms'] is None
    assert common_timing([-1000,1000])['cv'] is None


def test_session_comparison_requires_all_completed_block_context():
    record=row({'completed':2})
    data=json.loads(record.payload_json)
    data['children']={'blocks':[{'block_id':'b','ordinal':0,'status':'COMPLETED'}],
        'summaries':[{'scope':'BLOCK','block_id':'b','comparison_key':'verified-context'}]}
    record.payload_json=json.dumps(data)
    assert normalize_record(record)['comparison_group']
    data['children']['summaries'][0]['comparison_key']=None
    record.payload_json=json.dumps(data)
    assert normalize_record(record)['comparison_group'] is None


def test_shared_golden_common_timing_vectors():
    from pathlib import Path
    from app.services.mobile_metric_service import common_timing
    fixture=json.loads((Path(__file__).parent/'fixtures/common-timing-v1.json').read_text())
    for case in fixture['cases']:
        result=common_timing(case['samples_us'])
        assert result['mean_ms'] == case['mean_ms'],case['name']
        if case['std_ms'] is None:assert result['std_ms'] is None
        else:assert abs(result['std_ms']-case['std_ms'])<1e-12
        if case['cv_ppm'] is None:assert result['cv'] is None
        else:assert round(result['cv']*1000000)==case['cv_ppm']


def test_switch_cost_and_bad_legacy_shapes_are_safe():
    result=normalize_record(row({'switch_median_difference':{'numerator_us':-6000,'denominator':2}}))
    assert next(m for m in result['metrics'] if m['key']=='switch_median_difference')['value']==-3
    record=row({'rates':{'primary':{'numerator':10**400,'denominator':1}},'quality_flags':None})
    assert normalize_record(record)['metrics'][0]['value'] is None


def test_piece_trace_and_explicit_content_conditions():
    record=row({'total_notes':1,'matched_notes':[0],'content_id':'song','content_hash':'a'*64,
        'tempo_bpm':60,'practice_mode':'guided','judgement_version':'piece-timing-v1',
        'onset_tolerance_us':100,'release_tolerance_us':100,
        'performance_trace':{'notes':[{'wall_start_us':1000,'hold_duration_us':2500}], 'pauses':[]}})
    record.record_type='PIECE_PERFORMANCE'
    result=normalize_record(record,include_traces=True)
    assert result['traces'][0]['points'][0]=={'offset_ms':1,'value':2.5}
    assert result['comparison_group']
    data=json.loads(record.payload_json);summary=json.loads(data['record']['result_json']);summary.pop('practice_mode');data['record']['result_json']=json.dumps(summary);record.payload_json=json.dumps(data)
    assert normalize_record(record)['comparison_group'] is None


def test_face_result_readback_includes_existing_quality(app_client,auth_headers,db,staff_user):
    from app.db.models import Patient,AssessmentSession,MicroExpressionResult,MobileFaceJob
    p=Patient(hospital_number='PFACEQUALITY',name='Quality Test',sex='UNKNOWN');db.add(p);db.flush()
    session=AssessmentSession(patient_id=p.id,session_type='MICRO_EXPRESSION_ONLY',status='COMPLETED');db.add(session);db.flush()
    result=MicroExpressionResult(assessment_session_id=session.id,model_name='test-fixture',quality_json=json.dumps({'keyframe_selection':{'apex_frame':8,'peak_motion':.12}}))
    db.add(result);db.flush()
    job=MobileFaceJob(patient_id=p.id,operator_id=staff_user.id,status='SUCCESS',result_id=result.id,assessment_session_id=session.id)
    db.add(job);db.commit()
    response=app_client.get('/api/integration/v1/face/jobs/'+job.id,headers=auth_headers)
    assert response.status_code==200,response.text
    assert response.json()['result']['quality']['keyframe_selection']['apex_frame']==8


def test_unknown_versions_stay_raw_without_reinterpreted_metrics():
    record=row({'completed':2})
    record.metric_version='metrics-future'
    result=normalize_record(record)
    assert result['availability']=='UNSUPPORTED_VERSION'
    assert result['metrics']==[]


def test_metric_contract_provenance_and_missing_reason():
    result=normalize_record(row({'rates':{'primary':{'numerator':0,'denominator':0}}}))
    assert result['source']=='PianoForParkinson'
    assert result['metrics'][0]['missing_reason']=='ZERO_DENOMINATOR'
    assert result['metrics'][0]['sample_count']==0


def test_metric_filters_apply_before_summary_pagination(app_client,auth_headers,db,staff_user):
    from app.db.models import Patient,ExternalPracticeRecord
    patient=Patient(hospital_number='PFILTER',name='Filter Test',sex='UNKNOWN');db.add(patient);db.flush()
    for i,task in enumerate(['G2_INHIBITION','M1_ALTERNATE']):
        payload=json.loads(row({'completed':i}).payload_json);payload['record']['task_id']=task
        db.add(ExternalPracticeRecord(patient_id=patient.id,operator_id=staff_user.id,device_id='filter-device',source_record_id=str(i),record_type='PIANO_SESSION',schema_version='flutter-v4',task_version='task-1',metric_version='metrics-2.1.0',origin='FilterApp',payload_sha256=str(i)*64,payload_json=json.dumps(payload),captured_at_ms=(i+1)*1000))
    db.commit()
    root='/api/integration/v1/metric-series'
    def get(**params):return app_client.get(root,headers=auth_headers,params={'patient_id':patient.id,**params})
    assert [r['task_id'] for r in get(task_id='G2_INHIBITION',limit=1).json()['items']]==['G2_INHIBITION']
    assert get(source='other').json()['items']==[]
    assert len(get(start_ms=2000,end_ms=2000,metric_version='metrics-2.1.0').json()['items'])==1
    assert get(start_ms=2001,end_ms=2000).status_code==422


def test_signed_error_groups_do_not_present_generic_cv_as_clinical_score():
    record=row({'completed':2})
    payload=json.loads(record.payload_json)
    payload['children']={'attempts':[
        {'attempt_id':'a','validity':'VALID','result_json':json.dumps({'beat_error_us':-1000})},
        {'attempt_id':'b','validity':'VALID','result_json':json.dumps({'beat_error_us':-2000})}], 'events':[]}
    record.payload_json=json.dumps(payload)
    metrics={m['key']:m for m in normalize_record(record)['metrics']}
    assert metrics['common.beat_signed.cv']['value'] is None
    assert metrics['common.beat_signed.cv']['missing_reason']=='NOT_APPLICABLE'
    assert metrics['common.beat_signed.mean_ms']['value']==-1.5


def test_different_source_never_shares_comparison_group():
    first=row({'comparison_key':'same-context'})
    second=row({'comparison_key':'same-context'})
    first.origin='PianoForParkinson';second.origin='OtherApp'
    assert normalize_record(first)['comparison_group'] != normalize_record(second)['comparison_group']
