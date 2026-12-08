import assert from 'node:assert/strict'
import test from 'node:test'
import { pointsForMetric, formatMetric } from '../src/followup/mobileMetrics.ts'

test('zero is valid, null is missing, unknown comparison groups are isolated', () => {
  const metric = {key:'rates.primary',value:0,unit:'ratio',availability:'AVAILABLE'}
  assert.equal(formatMetric(metric), '0%')
  assert.equal(formatMetric({...metric,value:null,availability:'NO_SAMPLES'}), '—')
  const rows = [1,2].map(i => ({record_id:String(i),captured_at_ms:i*1000,comparison_group:null,metrics:[metric]}))
  const points = pointsForMetric(rows, 'rates.primary')
  assert.equal(points.length,2)
  assert.notEqual(points[0]?.version, points[1]?.version)
})
test('missing timestamps and missing values are excluded, never zero-filled', () => {
  assert.deepEqual(pointsForMetric([{record_id:'a',captured_at_ms:null,comparison_group:'same',metrics:[]}], 'x'), [])
})

test('an unavailable sample breaks a same-condition curve',()=>{
  const rows=[1,null,3].map((value,i)=>({record_id:String(i),captured_at_ms:(i+1)*1000,comparison_group:'same',metrics:[{key:'x',value,unit:'number',availability:value===null ? 'NO_SAMPLES' : 'AVAILABLE'}]}))
  const points=pointsForMetric(rows,'x')
  assert.equal(points.length,2)
  assert.notEqual(points[0]?.version,points[1]?.version)
})
