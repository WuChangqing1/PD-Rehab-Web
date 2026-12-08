<script setup lang="ts">
import {computed, ref, watch} from 'vue'
import {http} from '@/api/client'
import {t, locale} from '@/i18n'
import TrendChart from './TrendChart.vue'
import MobileMetricCard from './MobileMetricCard.vue'
import {metricLabel, taskLabel, pointsForMetric, pointsForTrace} from '@/followup/mobileMetrics'
import type {MobileMetricRecord} from '@/followup/mobileMetrics'
import type {TrendUnit} from '@/followup/trends'
const props=defineProps<{patientId:string;recordId?:string}>()
const rows=ref<MobileMetricRecord[]>([]), busy=ref(false), failed=ref(false)
const next=ref<number|null>(null), selected=ref('')
let epoch=0
let pendingRefresh=false
const newRecordsAvailable=ref(false),browsingHistory=ref(false)
function refresh(){
  if(props.recordId)return
  if(busy.value){pendingRefresh=true;return}
  if(browsingHistory.value){newRecordsAvailable.value=true;return}
  void load()
}
defineExpose({refresh})
const draftType=ref(''),draftTask=ref(''),draftVersion=ref(''),draftSource=ref(''),fromDate=ref(''),toDate=ref(''),condition=ref('')
const applied=ref<Record<string,string|number>>({})
const invalidDates=computed(()=>!!fromDate.value && !!toDate.value && fromDate.value>toDate.value)
const tasks=computed(()=>[...new Set(['S1_GUIDED','S2_RHYTHM','G1_MEMORY','G2_INHIBITION','G3_SWITCH','M1_ALTERNATE','M2_DUAL_ZONE',...rows.value.flatMap(r=>r.task_id ? [r.task_id] : [])])])
const groups=computed(()=>[...new Set(rows.value.flatMap(r=>r.comparison_group ? [r.comparison_group] : []))])
const primaryKeys=new Set(['rates.primary','rates.unassisted_primary','rates.assisted_primary','timing_groups.first_response.mean','timings.mean','timings.p95','sample_counts.valid','active_duration','piece.match_ratio','piece.matched_notes','piece.total_notes','piece.wrong_presses','piece.tempo_bpm','piece.score_duration','piece.pause_duration','dance.playback_duration','dance.coverage_duration','dance.coverage_ratio','dance.parts','dance.completed_parts'])
const coreMetrics=computed(()=>metrics.value.filter(m=>primaryKeys.has(m.key)))
const extraMetrics=computed(()=>metrics.value.filter(m=>!primaryKeys.has(m.key)))
function applyFilters(){
  if(invalidDates.value)return
  applied.value={...(draftType.value ? {record_type:draftType.value} : {}),...(draftTask.value ? {task_id:draftTask.value} : {}),...(draftVersion.value.trim() ? {metric_version:draftVersion.value.trim()} : {}),...(draftSource.value.trim() ? {source:draftSource.value.trim()} : {}),...(fromDate.value ? {start_ms:Date.parse(fromDate.value+'T00:00:00+08:00')} : {}),...(toDate.value ? {end_ms:Date.parse(toDate.value+'T23:59:59.999+08:00')} : {})}
  condition.value='';void load()
}
const keys=computed(()=>[...new Set(rows.value.flatMap(r=>r.metrics.map(m=>m.key)))])
const label=(key:string)=>metricLabel(key,locale.value==='en')
const metrics=computed(()=>rows.value[0]?.metrics ?? [])
const points=computed(()=>pointsForMetric(condition.value ? rows.value.filter(r=>r.comparison_group===condition.value) : rows.value,selected.value))
const unit=computed(()=>(rows.value.flatMap(r=>r.metrics).find(m=>m.key===selected.value)?.unit ?? 'number') as TrendUnit)
async function load(more=false){
  const request=++epoch
  busy.value=true;failed.value=false
  if(!more){rows.value=[];next.value=null;newRecordsAvailable.value=false;browsingHistory.value=false}else{browsingHistory.value=true}
  try{
    if(props.recordId){
      const {data}=await http.get<MobileMetricRecord>(`/integration/v1/records/${encodeURIComponent(props.recordId)}/metrics`,{params:{patient_id:props.patientId}})
      if(request!==epoch)return
      rows.value=[data]
    }else{
      const {data}=await http.get<{items:MobileMetricRecord[];next_offset:number|null}>('/integration/v1/metric-series',{params:{...applied.value,patient_id:props.patientId,limit:30,offset:more ? next.value : 0}})
      if(request!==epoch)return
      rows.value=more ? [...new Map([...rows.value,...data.items].map(row=>[row.record_id,row])).values()] : data.items;next.value=data.next_offset
    }
    if(!keys.value.includes(selected.value))selected.value=keys.value[0] ?? ''
  }catch{if(request===epoch)failed.value=true}
  finally{if(request===epoch){busy.value=false;if(pendingRefresh){pendingRefresh=false;refresh()}}}
}
watch(()=>[props.patientId,props.recordId],()=>{pendingRefresh=false;newRecordsAvailable.value=false;applied.value={};draftType.value='';draftTask.value='';draftVersion.value='';draftSource.value='';fromDate.value='';toDate.value='';condition.value='';void load()},{immediate:true})
</script>
<template>
<section class="mobile-metrics" v-loading="busy">
  <h3>{{t(recordId ? 'App训练指标' : 'App指标趋势')}}</h3>
  <div v-if="!recordId" class="mobile-metrics__filters">
    <el-select v-model="draftType" :aria-label="t('记录类型')" :placeholder="t('全部记录类型')" clearable><el-option value="PIANO_SESSION" :label="t('钢琴练习')"/><el-option value="PIECE_PERFORMANCE" :label="t('曲目演奏')"/><el-option value="DANCE_SESSION" :label="t('课程跟练')"/></el-select>
    <el-select v-model="draftTask" :aria-label="t('任务')" :placeholder="t('全部任务')" clearable filterable><el-option v-for="task in tasks" :key="task" :value="task" :label="taskLabel(task,locale==='en')"/></el-select>
    <el-input v-model="draftVersion" :aria-label="t('指标版本')" :placeholder="t('指标版本')" clearable/>
    <el-input v-model="draftSource" :aria-label="t('来源')" :placeholder="t('来源')" clearable/>
    <label>{{t('开始日期')}}<input v-model="fromDate" type="date" :max="toDate||undefined"/></label><label>{{t('结束日期')}}<input v-model="toDate" type="date" :min="fromDate||undefined"/></label>
    <el-button :disabled="invalidDates" :loading="busy" @click="applyFilters">{{t('应用筛选')}}</el-button>
  </div>
  <div v-if="newRecordsAvailable" role="status"><span>{{t('有新同步记录')}}</span> <el-button @click="load()">{{t('刷新指标')}}</el-button></div>
  <el-alert v-if="invalidDates" type="warning" :closable="false" :title="t('起始日期不能晚于结束日期')"/>
  <el-alert v-if="failed" type="error" :closable="false" :title="t('指标读取失败，请重试')"/>
  <el-button v-if="failed" @click="load()">{{t('重试')}}</el-button>
  <div v-if="!busy && !failed && !keys.length" class="pd-empty">{{t(rows.some(r=>r.availability==='UNSUPPORTED_VERSION') ? '此版本尚无适配规则，可在详情中查看原始记录' : '该记录暂无可用的结构化指标')}}</div>
  <template v-if="recordId && metrics.length">
    <div class="mobile-metrics__grid"><MobileMetricCard v-for="m in coreMetrics" :key="m.key" :metric="m" :label="label(m.key)"/></div>
    <details v-if="extraMetrics.length" class="mobile-metrics__extra"><summary>{{t('更多指标')}}（{{extraMetrics.length}}）</summary><div class="mobile-metrics__grid"><MobileMetricCard v-for="m in extraMetrics" :key="m.key" :metric="m" :label="label(m.key)"/></div></details>
    <template v-for="trace in rows[0]?.traces ?? []" :key="trace.key">
      <h4>{{label(trace.key)}}</h4>
      <TrendChart :points="pointsForTrace(rows[0]!,trace.key)" :label="label(trace.key)" unit="ms"/>
    </template>
  </template>
  <template v-else-if="keys.length">
    <el-select v-model="selected" :aria-label="t('选择指标')" filterable class="mobile-metrics__select">
      <el-option v-for="key in keys" :key="key" :value="key" :label="label(key)"/>
    </el-select>
    <el-select v-model="condition" :aria-label="t('比较条件')" :placeholder="t('全部比较条件')" clearable class="mobile-metrics__select"><el-option v-for="(group,index) in groups" :key="group" :value="group" :label="t('条件组')+' '+(index+1)"/></el-select>
    <p>{{t('只连接相同任务、参数与版本的记录；缺少比较条件时单独显示。')}}</p>
    <TrendChart :points="points" :label="label(selected)" :unit="unit"/>
  </template>
  <el-button v-if="!recordId && next!==null" @click="load(true)" :loading="busy">{{t('加载更多')}}</el-button>
</section>
</template>
<style scoped>
.mobile-metrics{min-width:0;margin:20px 0}.mobile-metrics h3{font-size:19px}.mobile-metrics p{font-size:14px;color:var(--pd-text-secondary,#586b81)}
.mobile-metrics__filters{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:16px}.mobile-metrics__filters>.el-select,.mobile-metrics__filters>.el-input{width:min(100%,200px)}.mobile-metrics__filters label{display:flex;flex-direction:column;gap:4px;font-size:13px}.mobile-metrics__filters input{font:inherit;color:inherit;border:1px solid var(--el-border-color);border-radius:5px;padding:7px;max-width:100%;box-sizing:border-box}.mobile-metrics__extra{margin-top:14px}.mobile-metrics__extra summary{cursor:pointer;padding:10px 0;font-size:16px}.mobile-metrics__grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:12px}.mobile-metrics__item{display:flex;flex-direction:column;gap:6px;padding:14px;border:1px solid var(--el-border-color);border-radius:10px;overflow-wrap:anywhere}.mobile-metrics__item strong{font-size:23px}.mobile-metrics__item small{font-weight:normal;font-size:13px}.mobile-metrics__select{width:min(100%,440px);margin-bottom:12px}
</style>
