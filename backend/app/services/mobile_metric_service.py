"""Read-only App metric adapter. Never mutates original scores or payloads.

App sample CV and Web population CV remain distinct definitions. Comparison
requires an App-generated comparison key plus all wire versions and task ID.
"""
import hashlib
from itertools import islice
import json
import math

VERSION = 'app-native-adapter-v1'


def _object(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (ValueError, TypeError):
            return {}
    return value if isinstance(value, dict) else {}


def _entries(value):
    return islice(_object(value).items(),100)


def _identity(row):
    received=getattr(row,'created_at',None)
    return dict(patient_id=getattr(row,'patient_id',None), source_record_id=getattr(row,'source_record_id',None),
        received_at=(received.isoformat().replace('+00:00','Z') if received.tzinfo else received.isoformat()+'Z') if received is not None else None,
        source=getattr(row,'origin','PianoForParkinson'))


def _number(value):
    try:
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    except OverflowError:
        return False


def common_timing(values):
    from app.utils.piano_metrics import _mean, _std, _cv
    usable = [v/1000 for v in values if _number(v)]
    return {'samples':len(usable), 'mean_ms':_mean(usable),
            'std_ms':_std(usable), 'cv':_cv(usable)}


def _common_from_raw(payload):
    children = _object(payload.get('children'))
    attempts = children.get('attempts')
    events = children.get('events')
    if not isinstance(attempts,list) or not isinstance(events,list):
        return {}
    groups = {k:[] for k in ('response_hit','beat_signed','beat_absolute','hold_valid','dual_signed')}
    valid = {a.get('attempt_id'):a for a in attempts if isinstance(a,dict) and isinstance(a.get('attempt_id'),str) and a.get('validity')=='VALID'}
    down = {}
    for a in valid.values():
        r = _object(a.get('result_json',a.get('result')))
        if r.get('outcome')=='HIT' and _number(r.get('rt_us')):
            groups['response_hit'].append(r['rt_us'])
        if _number(r.get('beat_error_us')):
            groups['beat_signed'].append(r['beat_error_us'])
            groups['beat_absolute'].append(abs(r['beat_error_us']))
        if _number(r.get('left_down_us')) and _number(r.get('right_down_us')):
            groups['dual_signed'].append(r['right_down_us']-r['left_down_us'])
    for e in sorted((e for e in events if isinstance(e,dict) and _number(e.get('seq'))), key=lambda e:e['seq']):
        aid=e.get('attempt_id')
        if not isinstance(aid,str) or aid not in valid or not _number(e.get('offset_us')):
            continue
        data=_object(e.get('payload_json',e.get('payload')))
        pointer=data.get('pointer_id')
        if not isinstance(pointer,(int,str,type(None))):
            continue
        identity=(aid,pointer)
        if e.get('kind')=='PAUSE_REQUESTED':
            down={k:v for k,v in down.items() if k[0]!=aid}
        elif e.get('kind')=='KEY_DOWN' and pointer is not None:
            down[identity]=e['offset_us']
        elif e.get('kind')=='KEY_UP':
            start=down.pop(identity,None)
            if start is not None and e['offset_us']>=start:
                groups['hold_valid'].append(e['offset_us']-start)
        elif e.get('kind')=='POINTER_CANCEL':
            down.pop(identity,None)
    output={key:common_timing(values) for key,values in groups.items()}
    for key in ('beat_signed','dual_signed'):output[key]['cv']=None
    return output


def _comparison_key(payload, summary):
    key=summary.get('comparison_key')
    if isinstance(key,str) and key:
        return key
    children=_object(payload.get('children'))
    blocks=children.get('blocks')
    summaries=children.get('summaries')
    if not isinstance(blocks,list) or not blocks or not isinstance(summaries,list):
        return None
    by_block={r.get('block_id'):r.get('comparison_key') for r in summaries if isinstance(r,dict) and isinstance(r.get('block_id'),str) and r.get('scope')=='BLOCK'}
    if not all(isinstance(b,dict) and isinstance(b.get('block_id'),str) and b.get('status')=='COMPLETED' and isinstance(b.get('ordinal'),int) and isinstance(by_block.get(b.get('block_id')),str) and by_block[b.get('block_id')] for b in blocks):
        return None
    return json.dumps([by_block[b['block_id']] for b in sorted(blocks,key=lambda b:b['ordinal'])],separators=(',',':'))


def normalize_record(row, *, include_traces=False):
    payload = _object(row.payload_json)
    record = _object(payload.get('record'))
    summary = _object(record.get('result_json'))
    if row.schema_version!='flutter-v4' or (row.record_type=='PIANO_SESSION' and row.metric_version not in ('metrics-1.0.0','metrics-2.0.0','metrics-2.1.0')):
        return dict(**_identity(row),record_id=row.id,record_type=row.record_type,task_id=None,
            captured_at_ms=row.captured_at_ms,definition_version=VERSION,schema_version=row.schema_version,
            task_version=row.task_version,metric_version=row.metric_version,availability='UNSUPPORTED_VERSION',
            comparison_group=None,comparison_reason='UNSUPPORTED_VERSION',quality_flags=[],metrics=[],traces=[])
    metrics = []
    traces = []
    def add(key, value, unit, *, reason='NOT_RECORDED', numerator=None, denominator=None, sample_count=None):
        valid = _number(value) and (unit != 'count' or isinstance(value,int))
        metrics.append(dict(key=key, value=value if valid else None, unit=unit,
            availability='AVAILABLE' if valid else reason,
            sample_count=sample_count if isinstance(sample_count,int) and _number(sample_count) and sample_count>=0 else None,
            missing_reason=None if valid else 'ZERO_DENOMINATOR' if key.startswith('rates.') and denominator==0 else {'NO_SAMPLES':'INSUFFICIENT_SAMPLES','INSUFFICIENT_SAMPLES':'INSUFFICIENT_SAMPLES','NOT_RECORDED':'NOT_COLLECTED','INVALID_VALUE':'INVALID_DATA'}.get(reason,reason),
            numerator=numerator if isinstance(numerator,int) and not isinstance(numerator,bool) and _number(numerator) else None,
            denominator=denominator if isinstance(denominator,int) and not isinstance(denominator,bool) and _number(denominator) else None,
            definition=f"{'common-timing-v1' if key.startswith('common.') else VERSION}:{key}"))
    for key, ratio in _entries(summary.get('rates')):
        if not isinstance(ratio, dict):
            continue
        n, d = ratio.get('numerator'), ratio.get('denominator')
        valid = all(isinstance(x, int) and not isinstance(x, bool) for x in (n,d)) and d > 0 and 0 <= n <= d
        add(f'rates.{key}', n/d if valid else None, 'ratio', reason='NO_SAMPLES' if d == 0 else 'INVALID_VALUE', numerator=n, denominator=d, sample_count=d)
    def timing(prefix, stats):
        if not isinstance(stats, dict):
            return
        count = stats.get('samples')
        total = stats.get('sum_us')
        add(prefix+'.mean', total/count/1000 if _number(total) and _number(count) and count > 0 else None, 'ms', reason='NO_SAMPLES',sample_count=count)
        n, d = stats.get('median_numerator_us'), stats.get('median_denominator')
        add(prefix+'.median', n/d/1000 if _number(n) and _number(d) and d > 0 else None, 'ms', reason='NO_SAMPLES',sample_count=count)
        p95 = stats.get('p95_us')
        add(prefix+'.p95', p95/1000 if _number(p95) else None, 'ms', reason='NO_SAMPLES',sample_count=count)
        cv = stats.get('cv_ppm')
        add(prefix+'.cv', cv/1000000 if _number(cv) else None, 'ratio', reason='INSUFFICIENT_SAMPLES',sample_count=count)
        add(prefix+'.samples', count, 'count')
    timing('timings', summary.get('timings'))
    for key, stats in _entries(summary.get('timing_groups')):
        timing('timing_groups.'+key, stats)
    for group in ('sample_counts','assistance_counts','error_counts','outcome_counts','beat_direction_counts'):
        for key, value in _entries(summary.get(group)):
            add(group+'.'+key, value, 'count')
    for key in ('completed','planned','longest_full_correct_sequence'):
        if key in summary:
            add(key, summary[key], 'count')
    if 'active_duration_us' in summary:
        value = summary['active_duration_us']
        add('active_duration', value/1000000 if _number(value) else None, 'sec')
    if row.record_type == 'PIECE_PERFORMANCE':
        total, matched = summary.get('total_notes'), summary.get('matched_notes')
        count = len(set(matched)) if isinstance(matched,list) and all(isinstance(x,int) for x in matched) else None
        add('piece.matched_notes', count, 'count')
        add('piece.total_notes', total, 'count')
        add('piece.match_ratio', count/total if count is not None and _number(total) and total > 0 and count <= total else None, 'ratio', reason='NO_SAMPLES', numerator=count, denominator=total)
        add('piece.wrong_presses', summary.get('wrong_presses'), 'count')
        add('piece.tempo_bpm', summary.get('tempo_bpm'), 'number')
        value = summary.get('duration_us')
        add('piece.score_duration', value/1000000 if _number(value) else None, 'sec')
        trace = _object(summary.get('performance_trace'))
        notes = trace.get('notes')
        if include_traces and isinstance(notes,list):
            points=[]
            for note in notes[:8192]:
                if not isinstance(note,dict):continue
                start=note.get('wall_start_us')
                hold=note.get('hold_duration_us')
                if hold is None and _number(note.get('touch_wall_end_us')) and _number(start):
                    hold=note['touch_wall_end_us']-start
                if _number(start) and _number(hold) and 0<=start<=86400000000 and 0<=hold<=86400000000:
                    points.append({'offset_ms':start/1000,'value':hold/1000})
            if points:traces.append({'key':'piece.hold_ms','unit':'ms','points':points})
        pauses = trace.get('pauses')
        if isinstance(pauses, list):
            valid = [p['end_us']-p['start_us'] for p in pauses if isinstance(p,dict) and _number(p.get('end_us')) and _number(p.get('start_us')) and p['end_us'] >= p['start_us']]
            add('piece.pause_duration', sum(valid)/1000000 if len(valid)==len(pauses) else None, 'sec')
    if row.record_type == 'DANCE_SESSION':
        for source,key in (('active_ms','playback_duration'),('covered_ms','coverage_duration')):
            value = summary.get(source)
            add('dance.'+key, value/1000 if _number(value) and value >= 0 else None, 'sec')
        parts = summary.get('parts')
        if isinstance(parts, list):
            parts = [p for p in parts if isinstance(p,dict)]
            add('dance.parts', len(parts), 'count')
            add('dance.completed_parts', sum(p.get('reached_end') is True for p in parts), 'count')
            durations = [p.get('duration_ms') for p in parts]
            covered = summary.get('covered_ms')
            total = sum(durations) if all(_number(v) and v > 0 for v in durations) else 0
            add('dance.coverage_ratio', covered/total if total > 0 and _number(covered) and 0 <= covered <= total else None, 'ratio', reason='NO_SAMPLES')
            for i, part in enumerate(parts[:100]):
                for key in ('active_ms','covered_ms','duration_ms','position_ms'):
                    value = part.get(key)
                    add(f'dance.parts.{i+1}.{key}', value/1000 if _number(value) and value >= 0 else None, 'sec')
    if 'switch_median_difference' in summary:
        difference=_object(summary.get('switch_median_difference'))
        n,d=difference.get('numerator_us'),difference.get('denominator')
        add('switch_median_difference',n/d/1000 if _number(n) and _number(d) and d>0 else None,'ms',reason='INSUFFICIENT_SAMPLES')
    flags = summary.get('quality_flags')
    flags = [f for f in flags[:30] if isinstance(f,str)] if isinstance(flags,list) else []
    common = _common_from_raw(payload) if row.record_type == 'PIANO_SESSION' else {}
    for group, stats in common.items():
        for key, value in stats.items():
            add('common.'+group+'.'+key, value, 'ratio' if key=='cv' else 'count' if key=='samples' else 'ms', reason='NOT_APPLICABLE' if key=='cv' and group in ('beat_signed','dual_signed') else 'NO_SAMPLES' if stats['samples']==0 else 'INSUFFICIENT_SAMPLES',sample_count=stats['samples'])
    task = record.get('task_id')
    task = task if isinstance(task,str) and len(task)<=100 else None
    versions = [VERSION, row.schema_version, row.task_version, row.metric_version, task, _comparison_key(payload, summary)]
    if row.record_type=='PIECE_PERFORMANCE':
        fields=('content_id','content_hash','practice_mode','judgement_version')
        numeric=('tempo_bpm','onset_tolerance_us','release_tolerance_us')
        if all(isinstance(summary.get(k),str) and summary[k] for k in fields) and all(_number(summary.get(k)) and summary[k]>0 for k in numeric):
            versions=[VERSION,row.schema_version,'piece-context-v1',json.dumps({k:summary[k] for k in fields+numeric},sort_keys=True)]
    elif row.record_type=='DANCE_SESSION':
        rates=summary.get('playback_rates_permille')
        parts=summary.get('parts')
        if summary.get('metric_context_version')=='dance-playback-context-v1' and isinstance(rates,list) and len(rates)==1 and _number(rates[0]) and rates[0]>0 and isinstance(parts,list) and parts and all(isinstance(p,dict) and isinstance(p.get('part_id'),str) and _number(p.get('duration_ms')) and p['duration_ms']>0 for p in parts) and isinstance(summary.get('content_id'),str) and isinstance(summary.get('content_version'),int):
            versions=[VERSION,row.schema_version,'dance-playback-context-v1',json.dumps({'content_id':summary['content_id'],'content_version':summary['content_version'],'rates':rates,'parts':[(p['part_id'],p['duration_ms']) for p in parts]},sort_keys=True)]
    versions.append(_identity(row)['source'])
    comparable = all(isinstance(v,str) and v for v in versions) and record.get('status') == 'COMPLETED' and 'PARTIAL' not in flags
    comparison = hashlib.sha256(json.dumps(versions, separators=(',',':')).encode()).hexdigest() if comparable else None
    return dict(**_identity(row),record_id=row.id, record_type=row.record_type, task_id=task,
        captured_at_ms=row.captured_at_ms, definition_version=VERSION,
        schema_version=row.schema_version, task_version=row.task_version, metric_version=row.metric_version,
        availability='AVAILABLE' if metrics else ('NO_METRICS' if payload else 'INVALID_PAYLOAD'),
        comparison_group=comparison, comparison_reason=None if comparison else 'MISSING_OR_PARTIAL_COMPARISON_CONTEXT',
        quality_flags=flags, metrics=metrics, traces=traces)
