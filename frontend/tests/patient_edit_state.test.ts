import test from 'node:test'
import assert from 'node:assert/strict'
import type {EmergencyContact} from '../src/types/index.ts'
import {createPatientForm,loadPatientForm,buildPatientPatch,applyBirthday,applyAgeYears,snapshotPatientForm,completeAge,estimatedBirthYears,patientSexIsValid,emergencyContactIsValid,type PatientForm} from '../src/patients/editState.ts'
test('loading includes medication time, and an untouched form produces no patch',()=>{
 const form=loadPatientForm({name:'档案',sex:'OTHER',medication_use_status:'USING',last_medication_time:'2026-10-17T01:30:00'})
 assert.equal(form.last_medication_time,'2026-10-17T09:30:00');assert.equal(form.sex,'OTHER')
 assert.deepEqual(buildPatientPatch(form,{...form}),{})
})
test('only changed fields are sent, clearing is null and zero is retained',()=>{
 const before=loadPatientForm({name:'档案',phone:'123',doctor_notes:'保留',disease_duration_years:1})
 assert.deepEqual(buildPatientPatch({...before,phone:'',disease_duration_years:0},before),{phone:null,disease_duration_years:0})
})
test('onset side starts unrecorded and is never copied from the affected side',()=>{
 assert.equal(createPatientForm().onset_side,'UNKNOWN')
 const form=loadPatientForm({affected_side:'LEFT'})
 assert.equal(form.onset_side,'UNKNOWN')
 assert.deepEqual(buildPatientPatch({...form,onset_side:'LEFT'},form),{onset_side:'LEFT'})
})
test('medication use status starts unrecorded and is independent of the on/off period',()=>{
 assert.equal(createPatientForm().medication_use_status,'UNKNOWN')
 const form=loadPatientForm({medication_state:'OFF'})
 assert.equal(form.medication_use_status,'UNKNOWN')
 assert.deepEqual(buildPatientPatch({...form,medication_use_status:'USING'},form),{medication_use_status:'USING'})
})
test('legacy medication text is never rewritten or lost',()=>{
 const legacy='左旋多巴/卡比多巴；某医院自备药'
 const loaded=loadPatientForm({current_medications:legacy,medication_use_status:'USING'})
 assert.equal(loaded.current_medications,legacy)
 assert.deepEqual(buildPatientPatch(loaded,loaded),{})
 const added=buildPatientPatch({...loaded,current_medications:legacy+'；普拉克索'},loaded)
 assert.deepEqual(added,{current_medications:legacy+'；普拉克索'})
})
test('age fallback and birthday stay mutually exclusive',()=>{
 const empty=createPatientForm();assert.equal(empty.age_years,null)
 const loaded=loadPatientForm({age_years:65,birthday:null});assert.equal(loaded.age_years,65)
 const patch=buildPatientPatch({...loaded,age_years:66},loaded);assert.deepEqual(patch,{age_years:66})
 const withAge:PatientForm={...createPatientForm(),age_years:65};applyBirthday(withAge,'1958-06-12')
 assert.equal(withAge.birthday,'1958-06-12');assert.equal(withAge.age_years,null)
 const withBirthday:PatientForm={...createPatientForm(),birthday:'1958-06-12'};applyAgeYears(withBirthday,70)
 assert.equal(withBirthday.age_years,70);assert.equal(withBirthday.birthday,null)
 applyAgeYears(withBirthday,undefined)
 assert.equal(withBirthday.age_years,null);assert.equal(withBirthday.birthday,null)
})
test('new form declares medication time and a changed time round trips through UTC',()=>{
 assert.equal(createPatientForm().last_medication_time,null)
 const before=createPatientForm();assert.equal(buildPatientPatch({...before,medication_use_status:'USING',last_medication_time:'2026-10-17T09:30:00'},before).last_medication_time,'2026-10-17T01:30:00.000Z')
})

test('contacts use deep snapshots, preserve partial legacy contacts, and can be removed',()=>{
 const form=loadPatientForm({name:'旧名',emergency_contact:'亲属',emergency_phone:null})
 const snapshot=snapshotPatientForm(form)
 assert.deepEqual(form.emergency_contacts,[{name:'亲属',relationship:null,phone:null}])
 assert.deepEqual(buildPatientPatch({...form,name:' 新名 '},snapshot),{name:'新名'})
 const contact={relationship:'家人',phone:'+86 138 0000 0000',name:'联系人'}
 assert.equal(emergencyContactIsValid(contact),true)
 assert.equal(emergencyContactIsValid({...contact,phone:'ABC123'}),false)
 ;(form.emergency_contacts as EmergencyContact[]).push(contact,contact,contact)
 assert.equal((buildPatientPatch(form,snapshot).emergency_contacts as unknown[]).length,4)
 assert.deepEqual(buildPatientPatch({...form,emergency_contacts:[]},snapshot),{emergency_contacts:[]})
 assert.deepEqual(loadPatientForm({emergency_contacts:[],emergency_contact:'旧名'}).emergency_contacts,[])
})
test('age calculation uses calendar dates and fallback yields a two-year range',()=>{
 assert.equal(completeAge('2024-02-29','2025-02-28'),0)
 assert.equal(completeAge('2024-02-29','2025-03-01'),1)
 assert.equal(completeAge('2025-12-31','2025-12-30'),null)
 assert.equal(completeAge('2025-02-29','2025-12-30'),null)
 assert.deepEqual(estimatedBirthYears(0,'2025-02-28'),[2024,2025])
 assert.equal(estimatedBirthYears(121,'2025-02-28'),null)
 const form=loadPatientForm({age_years:0,age_recorded_on:'2025-02-28'})
 assert.deepEqual(buildPatientPatch(form,snapshotPatientForm(form)),{})
})
test('historical sex is permitted only when unchanged and hidden medication edits are omitted',()=>{
 assert.equal(createPatientForm().sex,'')
 assert.equal(patientSexIsValid('UNKNOWN'),false)
 assert.equal(patientSexIsValid('OTHER','OTHER'),true)
 assert.equal(patientSexIsValid('UNKNOWN','OTHER'),false)
 const before=loadPatientForm({medication_use_status:'USING',medication_state:'ON',current_medications:'原用药'})
 assert.deepEqual(buildPatientPatch({...before,medication_use_status:'NOT_USING',medication_state:'OFF',current_medications:'新用药'},before),{medication_use_status:'NOT_USING'})
})
