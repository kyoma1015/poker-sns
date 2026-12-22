import assert from 'node:assert/strict'
import { searchReleaseDisplay, displayEV } from '../src/gto/releaseDisplay.ts'
import { oneBBRange, oneBBCertificate } from '../src/gto/oneBBRange.ts'
const query=oneBBRange.query, registry={[oneBBRange.certificateId]:oneBBCertificate}
const view=await searchReleaseDisplay(query,[oneBBRange],registry)
assert(view); assert.equal(Object.keys(view.hands).length,169)
assert.equal(view.profile.position,'BTN / SB')
assert.equal(view.range.conditionClass,'explicit_test')
for(const row of Object.values(view.hands)) {
 assert.equal(row.actions.length,2); assert(row.ev)
 assert.equal(row.actions[0].ev,null)
 assert.equal(row.actions[1].ev,null)
}
assert.match(displayEV(null),/未提供/)
assert.match(displayEV({valueBb:0,intervalBb:[0,0]}),/0.000 BB/)
assert.equal(await searchReleaseDisplay(query,[{...oneBBRange,equilibriumVerified:false}],registry),null)
assert.equal(await searchReleaseDisplay(query,[oneBBRange],{}),null)
assert.equal(await searchReleaseDisplay({...query,stage:'rfi',stackBb:'50',openBb:'3',threeBetBb:'10',fourBetBb:'21'},[oneBBRange],registry),null)
assert.equal(await searchReleaseDisplay(query,[{schema:'pokerid-offline-query-preview-v1',equilibriumVerified:true}],registry),null)
console.log('PASS:169 display, exact profile lookup, nullable action EV, existing certificate/research gates')
// Synthetic trusted-build fixtures exercise each ordinary query. These are
// transport tests, never strategy evidence or registry additions.
const { canonicalQuery, queryKey }=await import('../src/gto/rangeCatalog.ts')
const { rangePayloadDigest }=await import('../src/gto/rangeIntegrity.ts')
for(const stage of ['rfi','vs_open','vs_3bet','vs_4bet']) {
 const record=structuredClone(oneBBRange)
 record.id=`synthetic-display-${stage}`;record.certificateId=record.id
 record.query=canonicalQuery({...query,stage,stackBb:'50',openBb:'3.5',threeBetBb:'10.5',fourBetBb:'21'})
 record.conditionClass='formal';record.conditionName='synthetic transport test only'
 for(const row of Object.values(record.hands)) {
  row.evBb=6;row.evIntervalBb=[5.9,6.1];row.frequencies=[0,1]
  row.actionEvBb=[5,6];row.actionEvIntervalBb=[[4.9,5.1],[5.9,6.1]]
 }
 const cert={...oneBBCertificate,datasetId:record.id,queryKey:queryKey(record.query),verificationMethod:'deterministic_full_game',confidence:1,
   rangePayloadSha256:await rangePayloadDigest(record)}
 const accepted=await searchReleaseDisplay(record.query,[record],{[record.id]:cert})
 assert(accepted);assert.equal(accepted.profile.stage,stage);assert.equal(accepted.hands.AA.actions[1].ev.valueBb,6)
 record.hands.AA.evBb=6.01
 assert.equal(await searchReleaseDisplay(record.query,[record],{[record.id]:cert}),null)
}
console.log('PASS:four ordinary-stage synthetic certificate/content binding; post-review tampering rejected')
