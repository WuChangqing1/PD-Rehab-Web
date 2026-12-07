import type { EmergencyContact } from '../types/index'

/** Form snapshots preserve unchanged fields; only deliberate edits reach PATCH. */
export type PatientForm=Record<string,unknown>
export function createPatientForm():PatientForm {
 return {hospital_number:'',name:'',sex:'',birthday:null,age_years:null,age_recorded_on:null,phone:'',address:'',emergency_contacts:[],symptom_description:'',
 dominant_hand:'UNKNOWN',affected_side:'UNKNOWN',onset_side:'UNKNOWN',diagnosis_date:null,disease_duration_years:null,current_stage:'',
 current_medications:'',last_medication_time:null,medication_state:'UNKNOWN',medication_use_status:'UNKNOWN',medical_history:'',comorbidities:'',allergies:'',surgery_history:'',rehab_history:'',doctor_notes:''}
}
export function loadPatientForm(patient:Record<string,unknown>):PatientForm {
 const form=createPatientForm()
 for(const key of Object.keys(form))if(patient[key]!==undefined)form[key]=patient[key]
 form.emergency_contacts=patientEmergencyContacts(patient)
 const time=form.last_medication_time
 if(typeof time==='string'&&time){
  const date=new Date(/(?:Z|[+-]\d{2}:?\d{2})$/i.test(time)?time:time+'Z')
  if(Number.isFinite(date.getTime()))form.last_medication_time=new Date(date.getTime()+480*60_000).toISOString().slice(0,19)
 }
 return form
}
function normalize(key:string,value:unknown):unknown {
 if(key==='emergency_contacts')return (value as EmergencyContact[]).map(({id,name,relationship,phone})=>({
  ...(id?{id}:{}),name:name??null,relationship:relationship??null,phone:phone??null,
 }))
 if(key==='name'&&typeof value==='string')return value.trim()||null
 if(value==null||(typeof value==='string'&&!value.trim()))return null
 if(key==='last_medication_time'&&typeof value==='string'){
  const date=new Date(/(?:Z|[+-]\d{2}:?\d{2})$/i.test(value)?value:value+'+08:00')
  return Number.isFinite(date.getTime())?date.toISOString():value
 }
 return value
}
export function buildPatientPatch(form:PatientForm,snapshot?:PatientForm):PatientForm {
 const payload:PatientForm={}
 for(const key of Object.keys(createPatientForm())){
  if(key === 'hospital_number'||key==='age_recorded_on')continue
  if(form.medication_use_status!=='USING'&&['medication_state','current_medications','last_medication_time'].includes(key))continue
  const value=normalize(key,form[key])
  if(!snapshot||JSON.stringify(value)!==JSON.stringify(normalize(key,snapshot[key])))payload[key]=value
 }
 return payload
}
/** A known birthday always replaces the self-reported age fallback. */
export function applyBirthday(form:PatientForm,birthday:unknown):void {
 form.birthday=birthday||null
 if(form.birthday)form.age_years=null
}
/** Entering an age means the birthday is unknown; clear it instead of keeping two sources. */
export function applyAgeYears(form:PatientForm,age:unknown):void {
 const value=isPatientAge(age)?age:null
 form.age_years=value
 if(value!=null)form.birthday=null
}

export function snapshotPatientForm(form:PatientForm):PatientForm {
 return {...form,emergency_contacts:(form.emergency_contacts as EmergencyContact[]).map(contact=>({...contact}))}
}
export function patientEmergencyContacts(patient:Record<string,unknown>):EmergencyContact[] {
 if(Array.isArray(patient.emergency_contacts))return patient.emergency_contacts.map(contact=>({...contact}))
 const name=typeof patient.emergency_contact==='string'?patient.emergency_contact:null
 const phone=typeof patient.emergency_phone==='string'?patient.emergency_phone:null
 return name||phone?[{name,relationship:null,phone}]:[]
}
export function emergencyContactIsValid(contact:EmergencyContact):boolean {
 const phone=contact.phone?.trim()??''
 const digits=phone.replace(/[^0-9]/g,'').length
 return Boolean(contact.name?.trim()&&contact.relationship?.trim()&&/^\+?[0-9(][0-9 ().-]*$/.test(phone)&&digits>=7&&digits<=20)
}
export function patientSexIsValid(sex:unknown,initial?:unknown):boolean {
 return sex==='MALE'||sex==='FEMALE'||(sex===initial&&(sex==='UNKNOWN'||sex==='OTHER'))
}
export function isPatientAge(value:unknown):value is number {
 return typeof value==='number'&&Number.isInteger(value)&&value>=0&&value<=120
}
export function patientLocalDate(date=new Date()):string {
 const pad=(part:number)=>String(part).padStart(2,'0')
 return `${date.getFullYear()}-${pad(date.getMonth()+1)}-${pad(date.getDate())}`
}
function calendarYear(value:string):number|null {
 if(!/^\d{4}-\d{2}-\d{2}$/.test(value))return null
 const date=new Date(value+'T00:00:00Z')
 return Number.isFinite(date.getTime())&&date.toISOString().slice(0,10)===value?date.getUTCFullYear():null
}
export function completeAge(birthday:string,today=patientLocalDate()):number|null {
 const born=calendarYear(birthday),now=calendarYear(today)
 if(born===null||now===null||birthday>today)return null
 return now-born-Number(today.slice(5)<birthday.slice(5))
}
export function estimatedBirthYears(age:unknown,recordedOn:string|null=patientLocalDate()):[number,number]|null {
 const year=recordedOn?calendarYear(recordedOn):null
 return isPatientAge(age)&&year!==null?[year-age-1,year-age]:null
}
