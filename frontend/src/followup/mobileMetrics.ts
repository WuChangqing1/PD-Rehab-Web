import type { TrendPoint } from './trends.ts'
export type MobileMetric = {key:string; value:number|null; unit:string; availability:string; numerator?:number|null; denominator?:number|null;sample_count?:number|null;missing_reason?:string|null}
export type MobileMetricRecord = {record_id:string; captured_at_ms:number|null; comparison_group:string|null; metrics:MobileMetric[]; task_id?:string|null;availability?:string;source?:string; metric_version?:string|null; quality_flags?:string[]; traces?:{key:string;unit:string;points:{offset_ms:number;value:number}[]}[]}
export function formatMetric(metric: MobileMetric): string {
  if (metric.value == null || !Number.isFinite(metric.value) || metric.availability !== 'AVAILABLE') return '—'
  const scale = metric.unit === 'ratio' ? 100 : 1
  return new Intl.NumberFormat('en', {maximumFractionDigits:3}).format(metric.value * scale) + (metric.unit === 'ratio' ? '%' : '')
}
export function pointsForMetric(rows:MobileMetricRecord[], key:string): TrendPoint[] {
  const segments=new Map<string,number>()
  const ordered=rows.filter(row=>row.captured_at_ms!=null && row.captured_at_ms>=0 && row.captured_at_ms<=253402300799999 && Number.isFinite(new Date(row.captured_at_ms).valueOf())).slice().sort((a,b)=>a.captured_at_ms!-b.captured_at_ms!)
  const output:TrendPoint[]=[]
  for(const row of ordered){
    const base=row.comparison_group ?? `unmatched:${row.record_id}`
    const metric=row.metrics.find(m=>m.key===key)
    if(!metric || metric.value==null || !Number.isFinite(metric.value) || metric.availability!=='AVAILABLE'){
      segments.set(base,(segments.get(base) ?? 0)+1)
      continue
    }
    const segment=segments.get(base) ?? 0
    output.push({at:new Date(row.captured_at_ms!).toISOString(),value:metric.value,version:segment ? `${base}:gap:${segment}` : base})
  }
  return output
}
export const metricLabels:Record<string,string> = {
  'rates.primary':'主要正确比例','rates.unassisted_primary':'无帮助正确比例','rates.assisted_primary':'有帮助正确比例',
  'rates.position_accuracy':'位置正确率','rates.correct_actions':'正确动作比例',
  'rates.go_hit':'弹奏信号命中率','rates.go_omission':'弹奏信号漏按率','rates.go_wrong_key':'弹奏信号错键率','rates.go_extra_response':'额外响应率',
  'rates.no_go_commission':'等待信号误按率','rates.no_go_correct':'正确等待比例',
  'rates.rule_position':'位置规则正确比例','rates.rule_shape':'形状规则正确比例','rates.switch':'切换项正确比例','rates.non_switch':'非切换项正确比例',
  'rates.beat_omission':'节拍漏按率','rates.beat_wrong_key':'节拍错键率','rates.beat_extra_response':'节拍额外响应率',
  switch_median_difference:'切换反应中位数差',
  completed:'已完成项数',planned:'计划项数',active_duration:'有效练习时长',longest_full_correct_sequence:'最长完整正确序列',
  'piece.hold_ms':'逐键按住时长',
  'piece.matched_notes':'匹配音符数','piece.total_notes':'总音符数','piece.match_ratio':'匹配音符比例','piece.wrong_presses':'曲目错键次数','piece.tempo_bpm':'弹奏速度','piece.score_duration':'曲目时长','piece.pause_duration':'演奏暂停时长',
  'dance.playback_duration':'实际播放时长','dance.coverage_duration':'去重覆盖时长','dance.coverage_ratio':'视频覆盖比例','dance.parts':'总部分数','dance.completed_parts':'已播完部分数',
}
const segments:Record<string,string> = {
  common:'公共计时',response_hit:'正确命中反应延迟',beat_signed:'有方向节拍误差',beat_absolute:'节拍绝对误差',hold_valid:'有效按住时长',dual_signed:'双区有方向起按差',mean_ms:'平均值',std_ms:'总体标准差',key_hold:'按住时长',TOO_SHORT:'时值不足',WRONG_OR_EXTRA:'双区错键或多按',OUT_OF_SYNC:'双区时间差超限',
  timings:'任务用时',timing_groups:'时间分组',mean:'平均值',median:'中位数',p95:'P95',cv:'变异系数',samples:'样本数',
  sample_counts:'样本',assistance_counts:'辅助',error_counts:'操作错误',outcome_counts:'单项结果',beat_direction_counts:'节拍方向',
  valid:'有效项',interrupted:'中断',invalid:'无效项',unassisted:'无帮助项',assisted:'有帮助项',response_actions:'响应动作',valid_go:'有效弹奏信号',valid_no_go:'有效等待信号',
  user_pause:'主动暂停',help:'主动帮助',policy_hint:'策略提示',interrupted_retry:'中断重试',assisted_trials:'使用辅助的项目',
  short_press:'时值不足',outside:'键区外',disabled:'非激活键',overlap:'重叠',extra:'多按',out_of_window:'窗口外',omitted_positions:'遗漏位置',wrong_press:'错键',
  first_response:'首次响应',first_response_assisted:'有帮助首次响应',first_response_unassisted:'无帮助首次响应',hold:'按住时长',dual_gap:'双区时间差',alternate_hit_interval:'交替命中间隔',
  beat_error_absolute:'节拍绝对误差',beat_error_absolute_unassisted:'无帮助节拍绝对误差',window_duration:'响应窗口',switch_unassisted:'无帮助切换项',non_switch_unassisted:'无帮助非切换项',early:'提前',on_target:'正拍',late:'延后',
  dance:'视频跟练',parts:'分段',active_ms:'实际播放时长',covered_ms:'覆盖时长',duration_ms:'视频长度',position_ms:'播放位置',
  HIT:'命中',OMISSION:'漏按',WRONG_KEY:'错键',EXTRA_RESPONSE:'额外响应',COMMISSION:'等待时误按',CORRECT_WITHHOLD:'正确等待',SHORT_PRESS:'时值不足',
}
const englishLabels:Record<string,string>={
  'rates.primary':'Primary success ratio','rates.unassisted_primary':'Unassisted success ratio','rates.assisted_primary':'Assisted success ratio',
  'piece.match_ratio':'Matched note ratio','piece.matched_notes':'Matched notes','piece.total_notes':'Total notes','piece.wrong_presses':'Wrong key presses','piece.tempo_bpm':'Tempo (BPM)','piece.score_duration':'Score duration','piece.pause_duration':'Pause duration','piece.hold_ms':'Key hold duration',
  'dance.playback_duration':'Actual playback time','dance.coverage_duration':'Unique coverage time','dance.coverage_ratio':'Video coverage ratio','dance.parts':'Total parts','dance.completed_parts':'Finished parts',
  active_duration:'Active practice time',completed:'Completed items',planned:'Planned items',switch_median_difference:'Switching median difference',
}
export function metricLabel(key:string,english=false):string {
  if(english)return englishLabels[key] ?? key.split('.').map(s=>s.replaceAll('_',' ').replace(/^[a-z]/,c=>c.toUpperCase())).join(' / ')
  return metricLabels[key] ?? key.split('.').map(s=>segments[s] ?? s).join(' / ')
}
export function taskLabel(key:string,english=false):string {
  const tasks:Record<string,[string,string]>={G1_MEMORY:['旋律记忆','Melody memory'],G2_INHIBITION:['等待与反应','Wait and respond'],G3_SWITCH:['规则切换','Rule switching'],S1_GUIDED:['旋律引导','Guided melody'],S2_RHYTHM:['节拍跟随','Beat following'],M1_ALTERNATE:['左右键区交替','Alternating key zones'],M2_DUAL_ZONE:['双键区协同','Dual key-zone coordination']}
  return tasks[key] ? tasks[key]![english ? 1 : 0]+' ('+key+')' : key
}
export function pointsForTrace(row:MobileMetricRecord, key:string):TrendPoint[] {
  if(row.captured_at_ms==null || !Number.isFinite(row.captured_at_ms) || row.captured_at_ms<0 || row.captured_at_ms>253402300799999)return []
  const trace=row.traces?.find(t=>t.key===key)
  return (trace?.points ?? []).flatMap(point=>{
    if(!Number.isFinite(point.offset_ms) || !Number.isFinite(point.value) || point.offset_ms<0)return []
    const at=new Date(row.captured_at_ms!+point.offset_ms)
    return Number.isFinite(at.valueOf()) ? [{at:at.toISOString(),value:point.value,version:'piece-event-timing-v1'}] : []
  }).sort((a,b)=>a.at.localeCompare(b.at))
}
