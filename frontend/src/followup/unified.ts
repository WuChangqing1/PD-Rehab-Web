import type {FollowUpData,ExternalActivitySummary} from './types.ts'
import {buildActivities,type Activity} from './calendar.ts'
import {pointsForMetric,metricLabel} from './mobileMetrics.ts'
import type {MetricSpec} from './analysis.ts'
import type {TrendSeries,TrendUnit} from './trends.ts'
export type Platform='ALL'|'Web'|'App'
export function filterPlatform(data:FollowUpData,platform:Platform):FollowUpData{
 if(platform==='ALL')return data
 const ids=new Set(data.app_session_ids??[]),keep=(id:string)=>ids.has(id)===(platform==='App')
 return {...data,assessments:data.assessments.filter(r=>keep(r.id)),piano:data.piano.filter(r=>keep(r.id)),pose:data.pose.filter(r=>keep(r.id)),guided:data.guided.filter(r=>keep(r.id)),tapping:data.tapping.filter(r=>keep(r.assessment_session_id)),external:platform==='Web'?[]:data.external}
}
export function reportActivities(data:FollowUpData):Activity[]{
 const dated=buildActivities(data),undated:Activity[]=(data.external??[]).filter(r=>!r.at).map(r=>({id:r.id,kind:'external',at:'',day:'',label:r.task_id??r.record_type,status:r.status,completed:r.completed,source:'APP',raw:r,platform:'App'}))
 return [...new Map([...dated,...undated].map(r=>[r.kind+':'+r.id,r])).values()]
}
export function externalTaskKey(row:ExternalActivitySummary){return 'app:'+row.record_type+':'+(row.task_id??'unlabelled')}
export function appCharts(rows:ExternalActivitySummary[],english=false):Array<{spec:MetricSpec;built:TrendSeries}>{
 const completed=[...new Map(rows.filter(r=>r.completed).map(r=>[r.id,r])).values()]
 const records=completed.flatMap(r=>r.metric_record?[{...r.metric_record,captured_at_ms:r.at?Date.parse(r.at):null}]:[])
 const clocks=new Map<string,number>()
 for(const r of records)if(r.comparison_group&&r.captured_at_ms!=null){const key=r.comparison_group+':'+r.captured_at_ms;clocks.set(key,(clocks.get(key)??0)+1)}
 for(const r of records)if(r.comparison_group&&(clocks.get(r.comparison_group+':'+r.captured_at_ms)??0)>1)r.comparison_group+=':same-time:'+r.record_id
 const keys=[...new Set(records.flatMap(r=>r.metrics.map(m=>m.key))) ]
 return keys.map(key=>{
  const points=pointsForMetric(records,key),versions=[...new Set(points.flatMap(p=>p.version?[p.version]:[]))]
  const metric=records.flatMap(r=>r.metrics).find(m=>m.key===key)!
  return {spec:{key:'app:'+key,label:metricLabel(key,english),unit:metric.unit as TrendUnit},built:{points,versions,mixedVersions:versions.length>1,excludedNonHuman:0,skippedMissingValue:completed.length-points.length,skippedNoTimestamp:completed.filter(r=>!r.at).length}}
 })
}
