import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createRequire} from 'node:module'
import * as policy from '../src/staff/permissions.ts'
import * as state from '../src/patients/editState.ts'
import * as medications from '../src/patients/medicationCatalog.ts'
import * as rehab from '../src/patients/rehabQuestionnaire.ts'
const require=createRequire(import.meta.url),vue=require('vue'),ts=require('typescript')
function fixture(options:any={}){
 const patches:any[]=[],confirmations:string[]=[],moves:any[]=[],warnings:string[]=[]
 const patient={...state.createPatientForm(),id:'qa',name:'验收',sex:'OTHER',hospital_number:'P000001',last_medication_time:'2026-10-17T01:30:00',updated_at:'2026-10-17T00:00:00',...options.patient}
 const modules:any={'@/staff/permissions':policy,'@/stores/auth':{useAuthStore:()=>({user:{role:options.role??'DOCTOR'},permissions:policy.permissionsFor(options.role??'DOCTOR')})},vue:{...vue,onMounted:()=>{},onBeforeUnmount:()=>{},watch:()=>{}},'vue-router':{useRoute:()=>({params:{id:'qa'}}),useRouter:()=>({push:async(v:any)=>moves.push(v),back:()=>{}}),onBeforeRouteLeave:()=>{},onBeforeRouteUpdate:()=>{}},
 'element-plus':{ElMessage:{success:()=>{},info:()=>{},warning:(value:string)=>warnings.push(value)},ElMessageBox:{confirm:async(message:string)=>{confirmations.push(message);if(options.confirm)return options.confirm()}}},
 '@/api':{patientApi:{get:async()=>{if(options.loadFail)throw Error('offline');return patient},update:async(_id:string,payload:any)=>{patches.push(payload);if(options.fail)throw Error('offline');return patient}}},
 '@/api/client':{notifyError:()=>({message:'离线'})},'@/patients/editState':state,'@/patients/medicationCatalog':medications,'@/patients/rehabQuestionnaire':rehab,'@/utils/format':{MEDICATION_LABELS:{}}}
 const path=process.env.PATIENT_FORM_BASELINE??new URL('../src/pages/PatientFormPage.vue',import.meta.url)
 const script=readFileSync(path,'utf8').match(/<script setup lang="ts">([\s\S]*?)<\/script>/)![1]
 const output:any={};const compiled=ts.transpileModule(script+'\nexports.page={form,formRef,submit,loadPatient,saving,loadError,addContact,removeContact,contacts,birthYears,onAgeChange,rehabTypes,rehabFrequency,historyOpen,updateHistoryOpen,dirty,confirmLeave:typeof confirmLeave==="undefined"?null:confirmLeave}',{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText
 new Function('require','exports',compiled)((id:string)=>modules[id]??(id==='@/i18n'?{t:(value:unknown)=>value}:{}),output)
 output.page.formRef.value={validate:async()=>true}
 return {...output.page,patches,confirmations,moves,warnings}
}
test('unchanged edit does not confirm or send PATCH',async()=>{
 const page=fixture();await page.loadPatient();await page.submit()
 assert.equal(page.patches.length,0);assert.equal(page.confirmations.length,0)
})
test('cancelled save confirmation preserves edits without PATCH',async()=>{
 const page=fixture({confirm:async()=>{throw 'cancel'}});await page.loadPatient();page.form.phone='456';await page.submit()
 assert.equal(page.patches.length,0);assert.equal(page.form.phone,'456');assert.equal(page.saving.value,false)
})
test('confirmed save sends only changed fields plus version and ignores double clicks',async()=>{
 let resolve:any;const page=fixture({confirm:()=>new Promise(done=>resolve=done)})
 await page.loadPatient();page.form.phone='456';const first=page.submit();await Promise.resolve();await Promise.resolve()
 await page.submit();resolve();await first
 assert.equal(page.patches.length,1);assert.deepEqual(Object.keys(page.patches[0]).sort(),['expected_updated_at','phone'])
 assert.equal(page.moves.length,1)
})
test('failed save and cancelled navigation retain current edit content',async()=>{
 const page=fixture({fail:true});await page.loadPatient();page.form.phone='456';await page.submit()
 assert.equal(page.form.phone,'456');assert.equal(page.moves.length,0);assert.equal(page.saving.value,false)
})
test('a failed edit load cannot submit empty replacement data',async()=>{
 const page=fixture({loadFail:true});await page.loadPatient();await page.submit();assert.equal(page.patches.length,0)
})
test('nurse saves shared notes together with intake and concurrency version',async()=>{
 const page=fixture({role:'NURSE'});await page.loadPatient();page.form.phone='456';page.form.doctor_notes='本次观察';await page.submit()
 assert.deepEqual(Object.keys(page.patches[0]).sort(),['doctor_notes','expected_updated_at','phone'])
})

test('three contact additions and removal use one deep ordered PATCH with existing ids',async()=>{
 const historical={id:'legacy',name:'亲属',relationship:null,phone:null}
 const page=fixture({patient:{emergency_contacts:[historical]}})
 await page.loadPatient()
 for(const name of ['甲','乙','丙']){
  page.addContact()
  Object.assign(page.contacts.value.at(-1),{name,relationship:'家人',phone:'13800000000'})
 }
 page.removeContact(2)
 await page.submit()
 assert.deepEqual(page.patches[0].emergency_contacts,[historical,
  {name:'甲',relationship:'家人',phone:'13800000000'},{name:'丙',relationship:'家人',phone:'13800000000'},
 ])
})
test('new OTHER requires a description but untouched historical OTHER may be saved',async()=>{
 const legacy=rehab.composeRehabHistory('旧文字',{contact:'YES',types:['OTHER'],frequency:null})
 const page=fixture({patient:{rehab_history:legacy}})
 await page.loadPatient()
 assert.equal(page.rehabFrequency.value,'UNKNOWN')
 page.form.phone='13800000000'
 await page.submit()
 assert.equal(page.patches[0].rehab_history,undefined)
 const edited=fixture({patient:{rehab_history:legacy}})
 await edited.loadPatient()
 edited.rehabTypes.value=['HOME'];edited.rehabTypes.value=['HOME','OTHER']
 await edited.submit()
 assert.equal(edited.patches.length,0)
 assert.deepEqual(edited.warnings,['请填写其他训练说明'])
})
test('empty contact validation and native history toggle leave current edits intact',async()=>{
 const page=fixture({patient:{medical_history:'旧病史'}})
 await page.loadPatient()
 assert.equal(page.historyOpen.value,true)
 page.updateHistoryOpen({currentTarget:{open:false}})
 assert.equal(page.historyOpen.value,false)
 assert.equal(page.dirty.value,false)
 page.addContact()
 await page.submit()
 assert.equal(page.patches.length,0)
 assert.equal(page.warnings.length,1)
 assert.equal(page.contacts.value.length,1)
})

test('historical self-reported age without a record date gains a birth-year range only after an edit',async()=>{
 const page=fixture({patient:{age_years:0,age_recorded_on:null}})
 await page.loadPatient()
 assert.equal(page.birthYears.value,null)
 page.onAgeChange(1)
 const year=new Date().getFullYear()
 assert.deepEqual(page.birthYears.value,[year-2,year-1])
})
