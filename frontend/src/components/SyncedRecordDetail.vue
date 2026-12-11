<script setup lang="ts">
import {ref,watch,computed} from 'vue'
import {http,notifyError} from '@/api/client'
import {t} from '@/i18n'
import {formatDateTime} from '@/utils/format'
import MobileMetricsPanel from './MobileMetricsPanel.vue'
import TrainingFaceRecordings from './TrainingFaceRecordings.vue'
const props=defineProps<{patientId:string;recordId:string|null}>()
const emit=defineEmits<{close:[]}>()
const open=computed({get:()=>!!props.recordId,set:(value:boolean)=>{if(!value)emit('close')}})
const detail=ref<Record<string,any>|null>(null),busy=ref(false),failed=ref(false)
let epoch=0
async function load(){
 const request=++epoch,id=props.recordId,patient=props.patientId;detail.value=null;failed.value=false
 if(!id){busy.value=false;return}busy.value=true
 try{const {data}=await http.get('/integration/v1/records/'+encodeURIComponent(id),{params:{patient_id:patient}});if(request===epoch&&props.patientId===patient)detail.value=data}
 catch(error){if(request===epoch){failed.value=true;notifyError(error,'无法查看同步记录。')}}
 finally{if(request===epoch)busy.value=false}
}
watch(()=>[props.recordId,props.patientId],load,{immediate:true})
function capturedTime(value:unknown){if(typeof value!=='number'||value<0||value>253402300799999)return t('未记录');return formatDateTime(new Date(value).toISOString())}
const names:Record<string,string>={PIANO_SESSION:'钢琴练习',PIECE_PERFORMANCE:'曲目演奏',DANCE_SESSION:'康复视频',TRAINING_PLAN_EVENT:'计划执行记录'}
const measured=computed(()=>detail.value&&['PIANO_SESSION','PIECE_PERFORMANCE','DANCE_SESSION'].includes(detail.value.record_type))
</script>
<template>
 <el-dialog v-model="open" :title="t('记录详情')" width="min(92vw,800px)" destroy-on-close>
  <div v-loading="busy" class="synced-detail">
   <el-button v-if="failed" @click="load">{{t('重试')}}</el-button>
   <template v-if="detail">
    <dl><dt>{{t('项目')}}</dt><dd>{{t(names[detail.record_type]??detail.record_type)}}</dd><dt>{{t('来源')}}</dt><dd>App · {{detail.origin}}</dd><dt>{{t('训练发生时间')}}</dt><dd>{{capturedTime(detail.captured_at_ms)}}</dd><dt>{{t('同步时间')}}</dt><dd>{{formatDateTime(detail.received_at)}}</dd><dt>{{t('任务 / 指标版本')}}</dt><dd>{{detail.task_version??t('未记录')}} / {{detail.metric_version??t('未记录')}}</dd><dt>{{t('记录编号')}}</dt><dd>{{detail.source_record_id}}</dd></dl>
    <MobileMetricsPanel v-if="measured" :key="detail.id+'-metrics'" :patient-id="patientId" :record-id="detail.id"/>
    <TrainingFaceRecordings v-if="measured" :key="detail.id" :record-id="detail.id"/>
    <details><summary>{{t('查看原始 JSON')}}</summary><pre>{{JSON.stringify(detail.payload,null,2)}}</pre></details>
   </template>
  </div>
 </el-dialog>
</template>
<style scoped>
.synced-detail{min-height:80px}dl{display:grid;grid-template-columns:minmax(90px,auto) minmax(0,1fr);gap:10px 14px}dd{margin:0;overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:55vh;overflow:auto;background:#f5f7fa;padding:14px}summary{cursor:pointer;padding:12px 0}
</style>
