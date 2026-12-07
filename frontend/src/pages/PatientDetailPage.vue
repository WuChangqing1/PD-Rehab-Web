<script setup lang="ts">
/**
 * Patient record.
 *
 * This page is about *who the patient is*, not about doing things to them. It
 * used to carry a second copy of the whole navigation -- 开始综合评估 / 开始训练
 * buttons and four jump tabs -- so the same function could be entered from the
 * sidebar, the patient list and here, and none of them was canonical.
 *
 * Only two things remain: the record itself, and a summary of recent activity
 * that links to the one place each activity lives.
 */
import {t} from '@/i18n'
import { computed, ref, watch, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, Edit, ArrowUp, ArrowDown } from '@element-plus/icons-vue'

import { assessmentApi, patientApi, pianoApi, poseApi } from '@/api'
import OptionalValue from '@/components/OptionalValue.vue'
import { notifyError } from '@/api/client'
import { usePatientContextStore } from '@/stores/patientContext'
import { exerciseName } from '@/pose/exercises'
import { estimatedBirthYears, patientEmergencyContacts } from '@/patients/editState'
import { parseRehabHistory, rehabSummary } from '@/patients/rehabQuestionnaire'
import { practiceLabel } from '@/piano/catalogue'
import type { AssessmentSession, Patient, PianoSession, PoseSession } from '@/types'
import {
  AFFECTED_SIDE_LABELS,
  DOMINANT_HAND_LABELS,
  ONSET_SIDE_LABELS,
  MEDICATION_LABELS,
  MEDICATION_USE_STATUS_LABELS,
  SEX_LABELS,
  formatDate,
  displayRecordNote,
  formatDateTime,
  patientAgeDetail,
  SESSION_STATUS_LABELS,
  medicationTagType,
  displayPatientName,
} from '@/utils/format'

const route = useRoute()
const router = useRouter()
const store = usePatientContextStore()

const patientId = computed(() => String(route.params.id))
const loading = ref(false)
const patient = ref<Patient | null>(null)
const sessions = ref<AssessmentSession[]>([])
const piano = ref<PianoSession[]>([])
const pose = ref<PoseSession[]>([])

const basicOpen=ref(true),medicalOpen=ref(true)
let loadRequest=0
const latestAssessment = computed(() => sessions.value[0] ?? null)
const latestPiano = computed(() => piano.value[0] ?? null)
const latestPose = computed(() => pose.value[0] ?? null)

async function load() {
  const id=patientId.value,request=++loadRequest
  loading.value = true;patient.value=null;sessions.value=[];piano.value=[];pose.value=[]
  try {
    const loaded=await patientApi.get(id)
    if(request!==loadRequest||id!==patientId.value)return
    patient.value=loaded
    const [assessmentPage, pianoPage, posePage] = await Promise.all([
      assessmentApi.listSessions(id, 1, 5),
      pianoApi.history(id, 5),
      poseApi.history(id, 5),
    ])
    if(request!==loadRequest||id!==patientId.value)return
    sessions.value = assessmentPage.items
    piano.value = pianoPage.items
    pose.value = posePage.items
  } catch (error) {
    if(request===loadRequest)notifyError(error, '无法加载患者资料。')
  } finally {
    if(request===loadRequest)loading.value = false
  }
}

function edit() {
  router.push({ name: 'patient-edit', params: { id: patientId.value } })
}

/** Historical entries always show saved results without restarting collection. */
function openAssessment(session: AssessmentSession) {
  router.push({ name:'assessment-results', params:{sessionId:session.id}, query:{patientId:patientId.value} })
}

watch(patientId,async () => {
  await load()
  if (patient.value) await store.select(patient.value.id)
},{immediate:true})
onBeforeUnmount(()=>loadRequest++)
const basicFields=computed(()=>{
 const record=patient.value
 if(!record)return []
 const range=!record.birthday&&estimatedBirthYears(record.age_years,record.age_recorded_on??null)
 return [
  ['患者编号',record.hospital_number],['姓名',displayPatientName(record.name)],['性别',SEX_LABELS[record.sex]??record.sex],
  ['出生日期',record.birthday?formatDate(record.birthday):null],['年龄',patientAgeDetail(record)],
  ...(range?[['估算出生年份',range.join('–')+' · '+t('根据年龄推算，仅供参考，实际出生日期待核实')]]:[]),
  ['联系电话',record.phone],['家庭住址',record.address],
 ]
})
const contacts=computed(()=>patient.value?patientEmergencyContacts({...patient.value}):[])
const medicationFields=computed(()=>{
 const record=patient.value
 if(!record)return []
 const fields=[
  ['开关期状态',record.medication_state==='UNKNOWN'?null:MEDICATION_LABELS[record.medication_state]],
  ['帕金森相关用药',record.current_medications],
  ['末次用药时间',record.last_medication_time?formatDateTime(record.last_medication_time):null],
 ]
 return record.medication_use_status==='USING'?fields:fields.filter(([,value])=>value)
})
function visibleNotes(value:string|null|undefined){
 try{const data=JSON.parse(value||'{}');if(data.demo_dataset==='followup-showcase-v1'&&data.clinical_data===false)return null}catch{/* Ordinary clinician text remains visible. */}
 return displayRecordNote(value)
}
const medicalFields=computed(()=>{
 if(!patient.value)return []
 const rehab=parseRehabHistory(patient.value.rehab_history)
 return [
 ['症状描述',patient.value.symptom_description],['惯用手',patient.value.dominant_hand==='UNKNOWN'?null:DOMINANT_HAND_LABELS[patient.value.dominant_hand]],['主要受累侧',patient.value.affected_side==='UNKNOWN'?null:AFFECTED_SIDE_LABELS[patient.value.affected_side]],['起病侧',patient.value.onset_side==='UNKNOWN'?null:ONSET_SIDE_LABELS[patient.value.onset_side]],
 ['帕金森病首诊日期',patient.value.diagnosis_date?formatDate(patient.value.diagnosis_date):null],['病程',patient.value.disease_duration_years!=null?`${patient.value.disease_duration_years} 年`:null],['当前分期',patient.value.current_stage],
 ['用药情况',MEDICATION_USE_STATUS_LABELS[patient.value.medication_use_status]],
 ...(patient.value.medication_use_status==='USING'?medicationFields.value:[]),
 ['既往病史',patient.value.medical_history],['合并症',patient.value.comorbidities],['过敏史',patient.value.allergies],['手术史',patient.value.surgery_history],['康复史',rehab.text||null],['康复问卷',rehabSummary(rehab.answers,t)],['备注',visibleNotes(patient.value.doctor_notes)]
 ]})
const activities=computed(()=>[
 {label:'最近一次评估',at:latestAssessment.value?.started_at??null,note:latestAssessment.value?SESSION_STATUS_LABELS[latestAssessment.value.status]:null},
 {label:'最近一次钢琴训练',at:latestPiano.value?.started_at??null,note:latestPiano.value?practiceLabel(latestPiano.value.mode,latestPiano.value.recipe_id):null},
 {label:'最近一次芭蕾动作训练',at:latestPose.value?.started_at??null,note:latestPose.value?exerciseName(latestPose.value.exercise_type):null},
])
</script>

<template>
  <div v-loading="loading" class="pd-page">
    <router-link class="pd-back" :to="{ name: 'patients' }">
      <el-icon><ArrowLeft /></el-icon>{{ $t("返回患者档案") }}
    </router-link>

    <div class="pd-page-header">
      <div>
        <h1 class="pd-page-title">
          {{ displayPatientName(patient?.name) || $t('患者资料') }}
        </h1>
      </div>
      <el-button v-if="patient && !patient.is_deleted" :icon="Edit" @click="edit">{{ $t("编辑资料") }}</el-button>
    </div>

    <section class="pd-card patient-section">
      <div class="pd-card-header"><h2 class="pd-card-title">{{ $t("基本信息") }}</h2><el-button link type="primary" :icon="basicOpen?ArrowUp:ArrowDown" :aria-expanded="basicOpen" aria-controls="patient-basic" :aria-label="$t(basicOpen?'收起基本信息':'展开基本信息')" @click="basicOpen=!basicOpen">{{ $t(basicOpen?'收起':'展开') }}</el-button></div>
      <div v-show="basicOpen" id="patient-basic" class="pd-card-body">
        <dl class="record-values"><div v-for="[label,value] in basicFields" :key="String(label)"><dt>{{ $t(label) }}</dt><dd><OptionalValue :value="value" :localize="['性别','年龄'].includes(String(label))"/></dd></div></dl>
        <div v-if="contacts.length" class="record-subsection">
          <h3>{{ $t('紧急联系人') }}</h3>
          <dl v-for="(contact,index) in contacts" :key="contact.id ?? index" class="record-values contact-record">
            <div><dt>{{ $t('联系人姓名') }}</dt><dd><OptionalValue :value="contact.name" /></dd></div>
            <div><dt>{{ $t('与患者关系') }}</dt><dd><OptionalValue :value="contact.relationship" /></dd></div>
            <div><dt>{{ $t('紧急联系电话') }}</dt><dd><OptionalValue :value="contact.phone" /></dd></div>
          </dl>
        </div>
      </div>
    </section>
    <section class="pd-card patient-section">
      <div class="pd-card-header"><h2 class="pd-card-title">{{ $t("医疗资料") }}</h2><el-button link type="primary" :icon="medicalOpen?ArrowUp:ArrowDown" :aria-expanded="medicalOpen" aria-controls="patient-medical" :aria-label="$t(medicalOpen?'收起医疗资料':'展开医疗资料')" @click="medicalOpen=!medicalOpen">{{ $t(medicalOpen?'收起':'展开') }}</el-button></div>
      <div v-show="medicalOpen" id="patient-medical" class="pd-card-body">
        <dl class="record-values"><div v-for="[label,value] in medicalFields" :key="String(label)"><dt>{{ $t(label) }}</dt><dd><el-tag v-if="label==='开关期状态' && patient && value" :type="medicationTagType(patient.medication_state)">{{ $t(value) }}</el-tag><OptionalValue v-else :value="value" :localize="['惯用手','主要受累侧','起病侧','病程','用药情况'].includes(String(label))"/></dd></div></dl>
        <div v-if="patient && patient.medication_use_status!=='USING' && medicationFields.length" class="record-subsection">
          <h3>{{ $t('历史用药资料') }}</h3>
          <dl class="record-values"><div v-for="[label,value] in medicationFields" :key="String(label)"><dt>{{ $t(label) }}</dt><dd><OptionalValue :value="value" :localize="label==='开关期状态'" /></dd></div></dl>
        </div>
      </div>
    </section>
    <section class="pd-card patient-section">
      <div class="pd-card-header"><h2 class="pd-card-title">{{ $t("最近活动") }}</h2><el-button link type="primary" @click="router.push({name:'follow-up',query:{patientId}})">{{ $t("查看全部记录") }}</el-button></div>
      <div class="pd-card-body">
        <div class="desktop-only pd-table-scroll"><el-table :data="activities" style="width:100%"><el-table-column prop="label" :label="$t('项目')" min-width="180":formatter="(row: { label: unknown }) => $t(row.label)" /><el-table-column :label="$t('时间')" min-width="170"><template #default="{row}"><OptionalValue :value="row.at?formatDateTime(row.at):null"/></template></el-table-column><el-table-column :label="$t('说明')" min-width="140"><template #default="{row}"><OptionalValue :value="row.note" localize/></template></el-table-column></el-table></div>
        <div class="mobile-only"><article v-for="activity in activities" :key="activity.label" class="record-item"><strong>{{ $t(activity.label) }}</strong><p><OptionalValue :value="activity.at?formatDateTime(activity.at):null"/></p><OptionalValue :value="activity.note" localize/></article></div>
      </div>
    </section>
    <section class="pd-card patient-section">
      <div class="pd-card-header"><h2 class="pd-card-title">{{ $t("近期评估") }}</h2></div>
      <div class="pd-card-body">
        <div class="desktop-only pd-table-scroll"><el-table :data="sessions" style="width:100%" :empty-text="$t('暂无评估记录')"><el-table-column :label="$t('开始时间')" min-width="180"><template #default="{row}"><OptionalValue :value="row.started_at?formatDateTime(row.started_at):null"/></template></el-table-column><el-table-column :label="$t('状态')" min-width="110"><template #default="{row}">{{ $t(SESSION_STATUS_LABELS[row.status]) }}</template></el-table-column><el-table-column :label="$t('操作')" min-width="150" align="right"><template #default="{row}"><el-button link type="primary" @click="openAssessment(row)">{{ $t("查看本次评估") }}</el-button></template></el-table-column></el-table></div>
        <div class="mobile-only"><div v-if="!sessions.length" class="pd-empty">{{ $t("暂无评估记录") }}</div><article v-for="session in sessions" :key="session.id" class="record-item"><strong><OptionalValue :value="session.started_at?formatDateTime(session.started_at):null"/></strong><p>{{ $t(SESSION_STATUS_LABELS[session.status]) }}</p><el-button link type="primary" @click="openAssessment(session)">{{ $t("查看本次评估") }}</el-button></article></div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.patient-section { width:100%; min-width:0; }
.patient-section .pd-card-header { min-height:64px; }
.patient-section h2 { margin:0; }
.record-values { display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 28px;margin:0; }
.record-values>div { display:grid;grid-template-columns:130px minmax(0,1fr);gap:12px;align-items:start;min-width:0; }
.record-values dt { color:var(--pd-text-secondary);font-size:14px; }
.record-values dd { margin:0;font-size:14px;overflow-wrap:anywhere;white-space:pre-wrap; }
.record-subsection { margin-top:20px; padding-top:16px; border-top:1px solid var(--pd-border); }
.record-subsection h3 { margin:0 0 12px; font-size:16px; }
.contact-record + .contact-record { margin-top:14px; padding-top:14px; border-top:1px solid var(--pd-border); }
.record-item { padding:14px 0;border-bottom:1px solid var(--pd-border);font-size:14px; }
.record-item:last-child { border-bottom:0; }
.record-item p { margin:6px 0;color:var(--pd-text-secondary); }
@media(max-width:900px) { .record-values { grid-template-columns:1fr; } }
@media(max-width:767px) { .record-values>div { grid-template-columns:105px minmax(0,1fr); } .patient-section .pd-card-header { min-height:60px; } }
</style>
