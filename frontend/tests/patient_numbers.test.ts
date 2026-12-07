import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {displayHospitalNumber} from '../src/utils/format.ts'
test('displayed patient identifiers retain their distinguishing prefixes',()=>{
 assert.equal(displayHospitalNumber('DEMO-0001'),'DEMO-0001')
 assert.notEqual(displayHospitalNumber('DEMO-0001'),displayHospitalNumber('0001'))
 assert.equal(displayHospitalNumber('P000042'),'P000042')
})
test('ordinary patient creation has no editable identifier and edits show the disabled full number',()=>{
 const source=readFileSync(new URL('../src/pages/PatientFormPage.vue',import.meta.url),'utf8')
 assert.ok(!source.includes('v-model="form.hospital_number'))
 assert.match(source,/<el-input\s+:model-value="form.hospital_number as string"\s+disabled\b/)
 assert.match(readFileSync(new URL('../src/patients/editState.ts',import.meta.url),'utf8'),/key === 'hospital_number'/)
})

test('new patient number explains automatic assignment beneath the disabled input',()=>{
 const source=readFileSync(new URL('../src/pages/PatientFormPage.vue',import.meta.url),'utf8')
 assert.match(source,/<el-input[^\n]+系统自动生成[^\n]+\s+<div v-if="!isEdit" class="field-help">[^\n]+创建后由系统自动分配/)
})
