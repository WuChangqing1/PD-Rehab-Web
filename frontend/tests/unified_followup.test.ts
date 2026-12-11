import test from 'node:test'
import assert from 'node:assert/strict'
import {buildActivities,completedActivities,summarizeDays} from '../src/followup/calendar.ts'
import {appCharts,filterPlatform,reportActivities} from '../src/followup/unified.ts'
const record=(id:string,overrides:any={})=>({id,record_type:'PIANO_SESSION',source_record_id:id,category:'piano',task_id:'M1_ALTERNATE',status:'COMPLETED',completed:true,at:'2026-12-10T16:00:00Z',received_at:'2026-12-11T01:00:00Z',source:'PianoForParkinson',metric_record:{record_id:id,captured_at_ms:Date.parse('2026-12-10T16:00:00Z'),comparison_group:'same',metrics:[{key:'rates.primary',unit:'ratio',value:0,availability:'AVAILABLE'}]},...overrides})
const feed=(external:any[]=[])=>({assessments:[],piano:[],pose:[],guided:[],tapping:[],external,app_session_ids:[],exercise_names:{}} as any)
test('calendar unifies sources, deduplicates identity but not independent equal-valued sessions',()=>{
 const data=feed([record('a'),record('a'),record('b'),record('unfinished',{completed:false,status:'EXITED'}),record('event',{category:'other',completed:false}),record('undated',{at:null})]);
 const rows=completedActivities(buildActivities(data));assert.equal(rows.length,2);assert.equal(summarizeDays(rows)['2026-12-11']?.completedTraining,2)
 assert.equal(reportActivities(data).filter(r=>r.id==='undated').length,1)
})
test('App video clinical activity is counted once and respects platform filter',()=>{
 const data=feed();data.assessments=[{id:'video-session',started_at:'2026-12-11T01:00:00Z',session_type:'FINGER_TAPPING_RIGHT',status:'COMPLETED'}];data.app_session_ids=['video-session'];
 assert.equal(buildActivities(filterPlatform(data,'App')).length,1);assert.equal(buildActivities(filterPlatform(data,'Web')).length,0)
})
test('App zero/missing break lines; comparisons use trusted conditions and never join unknown versions',()=>{
 const a=record('a'),missing=record('m'),b=record('b'),different=record('c'),unknown=record('d');
 missing.metric_record.metrics[0].value=null;missing.metric_record.metrics[0].availability='NO_SAMPLES';
 for(const [i,row] of [a,missing,b,different,unknown].entries())row.metric_record.captured_at_ms+=i*1000
 different.metric_record.comparison_group='different';unknown.metric_record.comparison_group=null
 const charts=appCharts([a,missing,b,different,unknown]);const points=charts[0]!.built.points;
 assert.equal(points.length,4);assert.equal(points[0]!.value,0);assert.notEqual(points[0]!.version,points[1]!.version);assert.equal(new Set(points.map(p=>p.version)).size,4)
})
test('only completed measurements enter curves and video viewing is a separate category',()=>{
 const incomplete=record('i',{completed:false}),dance=record('d',{record_type:'DANCE_SESSION',category:'dance'});
 assert.equal(appCharts([incomplete]).length,0);assert.equal(buildActivities(feed([dance]))[0]?.kind,'external')
})
test('undated and invalid activity times never become year-10000 trend points',()=>{
 const r=record('invalid',{at:null});r.metric_record.captured_at_ms=253402300800000
 const charts=appCharts([r]);assert.equal(charts[0]!.built.points.length,0);assert.equal(charts[0]!.built.skippedNoTimestamp,1)
})
test('distinct records with the same time are retained without inventing a temporal comparison',()=>{
 const rows=[record('first'),record('second')];const chart=appCharts(rows)[0]!
 assert.equal(chart.built.points.length,2);assert.notEqual(chart.built.points[0]!.version,chart.built.points[1]!.version)
})
