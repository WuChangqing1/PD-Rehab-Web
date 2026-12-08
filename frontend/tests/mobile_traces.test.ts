import assert from 'node:assert/strict'
import test from 'node:test'
import { pointsForTrace } from '../src/followup/mobileMetrics.ts'
test('event traces require real timestamps and finite offsets',()=>{
  assert.deepEqual(pointsForTrace({record_id:'x',captured_at_ms:null,comparison_group:null,metrics:[],traces:[{key:'hold',unit:'ms',points:[{offset_ms:0,value:0}]}]},'hold'),[])
  assert.deepEqual(pointsForTrace({record_id:'x',captured_at_ms:1000,comparison_group:null,metrics:[],traces:[{key:'hold',unit:'ms',points:[{offset_ms:1e100,value:2}]}]},'hold'),[])
})
