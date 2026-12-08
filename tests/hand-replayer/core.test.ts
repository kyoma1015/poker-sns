import assert from 'node:assert/strict'
import {test} from 'node:test'
import {startRound,applyAction} from '../../src/hand-replayer/betting'
import {sidePots,publicSeat} from '../../src/hand-replayer/core'
import {rankSeven,settlePots} from '../../src/hand-replayer/showdown'
import {begin,move,deal,finish} from '../../src/hand-replayer/hand'
import type {Seat} from '../../src/hand-replayer/core'
const seat=(stack=100,committed=0):Seat=>({stack,committed,folded:false,reveal:'never'})
test('HU order and chip conservation',()=>{
 const c={seats:[seat(),seat()],button:0,hero:0,sb:1,bb:2,ante:2,anteMode:'bb' as const}
 let f=begin(c);assert.equal(f.round.next,0)
 f=move(f,'call');f=move(f,'check')
 f=deal(c,f,['As','Kd','2c']);assert.equal(f.round.next,1)
 f=move(f,'raise',10);f=move(f,'fold')
 const r=finish(c,f);assert.equal(r.unresolved,0)
 assert.equal(r.awards.reduce((a,b)=>a+b,0)+f.round.players.reduce((a,b)=>a+b.stack,0)+10,200)
})
test('side pots and unknown cards',()=>{
 const s=[seat(0,20),seat(0,50),seat(0,50)]
 assert.deepEqual(sidePots(s).map(p=>p.amount),[60,60])
 assert.equal(settlePots(s,[],0).unresolved,120)
})
test('wheel loses to six high straight',()=>{
 assert.ok(rankSeven(['2s','3h','4d','5c','6s','Kh','Qd'])>rankSeven(['As','2h','3d','4c','5s','Kh','Qd']))
})
test('hidden cards excluded',()=>{assert.equal(publicSeat({...seat(),cards:['As','Kd']},true).cards,undefined)})
test('short raise does not reopen',()=>{
 let r=startRound([seat(100),seat(100),seat(15)],2,1,2,0,'bb',false)
 r=applyAction(r,'raise',10);r=applyAction(r,'call');r=applyAction(r,'all-in')
 assert.throws(()=>applyAction(r,'raise',30))
})
