import assert from 'node:assert/strict'
import {test} from 'node:test'
import {startRound,applyAction} from '../../src/hand-replayer/betting'
import {sidePots,publicSeat,refundUncalled} from '../../src/hand-replayer/core'
import {rankSeven,settlePots} from '../../src/hand-replayer/showdown'
import {begin,move,deal,finish,confirmStartingStack,prepareSetup,selectSetupHero,changeBlindBasis} from '../../src/hand-replayer/hand'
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

test('cumulative short all-ins reopen a full raise',()=>{
 let r=startRound([seat(100),seat(14),seat(20),seat(100)],3,1,2,0,'bb',false)
 r=applyAction(r,'raise',10)
 r=applyAction(r,'all-in')
 r=applyAction(r,'all-in')
 r=applyAction(r,'call')
 assert.equal(r.next,0)
 r=applyAction(r,'raise',30)
 assert.equal(r.high,30)
 assert.equal(r.players.reduce((n,p)=>n+p.stack+p.committed,0),234)
})
test('odd chip goes clockwise from button',()=>{
 const s=[{...seat(0,5),cards:['2s','3s']},{...seat(0,5),cards:['4s','5s']},{...seat(0,5),folded:true}]
 const result=settlePots(s,['Ah','Kh','Qh','Jh','Th'],0)
 assert.deepEqual(result.awards,[7,8,0])
 assert.equal(result.unresolved,0)
})
test('showdown reveal is delayed',()=>{
 const s:Seat={...seat(),reveal:'showdown',cards:['As','Kd']}
 assert.equal(publicSeat(s,false).cards,undefined)
 assert.deepEqual(publicSeat(s,true).cards,s.cards)
})

test('BB ante remains dead money and does not create side-pot eligibility',()=>{
 const s=[seat(0,20),{...seat(0,30),antePaid:10},seat(0,50)]
 assert.deepEqual(sidePots(s),[{amount:70,eligible:[0,1,2]},{amount:30,eligible:[2]}])
})
test('short BB ante is preserved across streets',()=>{
 const c={seats:[seat(100),seat(2)],button:0,hero:0,sb:1,bb:2,ante:2,anteMode:'bb' as const}
 let f=begin(c);f=move(f,'call');f=deal(c,f,['As','Kd','2c']);
 assert.equal(f.round.players[1].antePaid,2)
 assert.equal(f.round.players.reduce((n,p)=>n+p.stack+p.committed,0),102)
 assert.deepEqual(sidePots(f.round.players),[{amount:2,eligible:[0,1]}])
})

test('uncalled refund excludes forced ante',()=>{
 const s=[seat(0,20),{...seat(0,40),antePaid:20}];
 assert.deepEqual(refundUncalled(s),s)
})

test('folded showdown-only cards stay hidden after hand ends',()=>{
 const s:Seat={...seat(),folded:true,reveal:'showdown',cards:['As','Kd']}
 assert.equal(publicSeat(s,true).cards,undefined)
})
test('BB ante does not increase amount to call in heads-up',()=>{
 const r=startRound([seat(100),seat(100)],0,1,2,2,'bb')
 assert.equal(r.players[1].paid,2)
 assert.equal(r.players[1].committed,4)
 assert.equal(r.high-r.players[0].paid,1)
 assert.equal(r.players.reduce((n,p)=>n+p.stack+p.committed,0),200)
})

import {positionName} from '../../src/hand-replayer/positions'
test('positions rotate with button for every table size',()=>{for(let n=2;n<=9;n++)for(let b=0;b<n;b++){const names=Array.from({length:n},(_,i)=>positionName(n,b,i));assert.equal(new Set(names).size,n);assert.equal(names[b],n===2?'BTN/SB':'BTN');assert.equal(names[(b+(n===2?1:2))%n],'BB');if(n>=4)assert.equal(names[(b+3)%n],'UTG')}})
test('nine handed sequential folds, open and heads-up flop',()=>{const c={seats:Array.from({length:9},()=>seat()),button:0,hero:0,sb:1,bb:2,ante:0,anteMode:'bb' as const};let f=begin(c);assert.equal(f.round.next,3);f=move(f,'fold');assert.equal(f.round.next,4);f=move(f,'raise',6);for(const i of [5,6,7,8,0,1]){assert.equal(f.round.next,i);f=move(f,'fold')}assert.equal(f.round.next,2);f=move(f,'call');assert.equal(f.round.next,-1);f=deal(c,f,['As','Kd','2c']);assert.equal(f.round.next,2);f=move(f,'check');assert.equal(f.round.next,4);f=move(f,'check');assert.equal(f.round.next,-1)})

test('manual unknown winners, split main and separate side pot',()=>{
 const s=[seat(0,20),seat(0,50),seat(0,50)]
 assert.deepEqual(settlePots(s,[],0,{0:[0],1:[2]}),{awards:[60,0,60],unresolved:0})
 assert.deepEqual(settlePots(s,[],0,{0:[0,1],1:[1,2]}),{awards:[30,60,30],unresolved:0})
 assert.equal(settlePots(s,[],0,{0:[0]}).unresolved,60)
 assert.throws(()=>settlePots(s,[],0,{1:[0]}))
 assert.throws(()=>settlePots(s,[],0,{0:[1,1]}))
 assert.throws(()=>settlePots([{...s[0],folded:true},s[1],s[2]],[],0,{0:[0]}))
})
test('manual final frame survives JSON save and repeated settlement',()=>{
 const c={seats:[seat(),seat()],button:0,hero:0,sb:1,bb:2,ante:0,anteMode:'bb' as const}
 let f=begin(c);f=move(f,'call');f=move(f,'check')
 for(const cards of [['As','Kd','2c'],['3h'],['9d']]){f=deal(c,f,cards);f=move(f,'check');f=move(f,'check')}
 assert.equal(finish(c,f).unresolved,4)
 f={...f,winners:{0:[1]}}
 const saved=JSON.parse(JSON.stringify({config:c,frames:[f]}))
 for(let i=0;i<2;i++)assert.deepEqual(finish(saved.config,saved.frames[0]),{awards:[0,4],unresolved:0})
})

test('folded blind layers merge and short HU excess is returned',()=>{
 const s=[seat(0,50),{...seat(99,1),folded:true},seat(0,20)]
 const closed=refundUncalled(s)
 assert.equal(closed[0].stack,30)
 assert.deepEqual(sidePots(closed),[{amount:41,eligible:[0,2]}])
})
test('unknown opponent can fold but cannot participate without stack',()=>{
 const c={seats:[seat(),{...seat(0),unknownStack:true}],button:0,hero:0,sb:1,bb:2,ante:0,anteMode:'bb' as const}
 let f=begin(c);f=move(f,'call');assert.equal(f.round.players[1].committed,2);assert.throws(()=>move(f,'check'));assert.equal(move(f,'fold').round.next,-1)
})

test('unknown BB can confirm exact forced payments without voluntary action',()=>{
 const c={seats:[seat(),{...seat(0),unknownStack:true}],button:0,hero:0,sb:1,bb:2,ante:2,anteMode:'bb' as const}
 const first=begin(c),last=move(first,'call')
 const resolved=confirmStartingStack(c,[first,last],4)
 assert.equal(resolved.config.seats[1].stack,4)
 assert.equal(resolved.frames[1].round.next,-1)
 assert.equal(resolved.frames[0].round.players[1].stack,0)
 assert.equal(resolved.frames[1].round.players[1].committed,4)
 assert.equal(resolved.frames[1].round.players.reduce((n,p)=>n+p.stack+p.committed,0),104)
 assert.equal(first.round.players[1].unknownStack,true)
 assert.equal(last.round.next,1)
})

test('short unknown BB rebuilds forced ante and refunds unmatched blind',()=>{
 const c={seats:[seat(),{...seat(0),unknownStack:true}],button:0,hero:0,sb:1,bb:2,ante:2,anteMode:'bb' as const}
 const first=begin(c),last=move(first,'call')
 const r=confirmStartingStack(c,[first,last],1)
 assert.equal(r.frames[0].round.players[1].antePaid,1)
 assert.equal(r.frames[0].round.players[1].paid,0)
 assert.equal(r.frames[1].round.next,-1)
 assert.deepEqual(r.frames[1].round.pending,[])
 const flop=deal(r.config,r.frames[1],['As','Kd','2c'])
 assert.equal(flop.round.players.reduce((n,p)=>n+p.stack+p.committed,0),101)
 assert.equal(flop.round.players[0].committed,0)
})
test('short unknown BB preserves nominal bring-in and closes action',()=>{
 const c={seats:[seat(),{...seat(0),unknownStack:true}],button:0,hero:0,sb:1,bb:2,ante:0,anteMode:'bb' as const}
 const first=begin(c),last=move(first,'call')
 const r=confirmStartingStack(c,[first,last],1)
 assert.equal(r.frames[0].round.players[1].paid,1)
 assert.equal(r.frames[1].round.next,-1)
})

test('forced-payment all-in confirmation does not permit a second action',()=>{
 const c={seats:[seat(),{...seat(0),unknownStack:true}],button:0,hero:0,sb:1,bb:2,ante:2,anteMode:'bb' as const}
 const first=begin(c),last=move(first,'call')
 const resolved=confirmStartingStack(c,[first,last],4)
 const current=resolved.frames[resolved.frames.length-1]
 assert.equal(resolved.frames.length,2)
 assert.equal(current.round.next,-1)
 for(const action of ['fold','check','call','raise','all-in'] as const)assert.throws(()=>move(current,action,8))
 assert.equal(current.round.players[1].committed,4)
})

import {assertMp4} from '../../src/hand-replayer/exportVideo'
const mp4Box=(type:string,payload:number[])=>{
 const bytes=new Uint8Array(8+payload.length)
 new DataView(bytes.buffer).setUint32(0,bytes.length)
 bytes.set(Array.from(type,c=>c.charCodeAt(0)),4)
 bytes.set(payload,8)
 return bytes
}
const mp4Fixture=()=>[mp4Box('ftyp',[105,115,111,109,0,0,0,0]),mp4Box('moov',[0]),mp4Box('mdat',[1,2,3])]
const mp4Blob=(parts:BlobPart[])=>new Blob(parts,{type:'video/mp4'})
test('MP4 accepts structurally valid container fixture',async()=>{await assertMp4(mp4Blob(mp4Fixture()))})
test('MP4 rejects WebM disguised by MIME',async()=>{await assert.rejects(assertMp4(mp4Blob([new Uint8Array([26,69,223,163,...Array(32).fill(0)])])))})
test('MP4 rejects empty file',async()=>{await assert.rejects(assertMp4(mp4Blob([])))})
test('MP4 rejects invalid box header',async()=>{const parts=mp4Fixture();new DataView(parts[0].buffer).setUint32(0,4);await assert.rejects(assertMp4(mp4Blob(parts)))})
test('MP4 rejects truncated media box',async()=>{const blob=mp4Blob(mp4Fixture());await assert.rejects(assertMp4(blob.slice(0,blob.size-1,'video/mp4')))})
test('MP4 rejects missing required boxes',async()=>{for(let i=0;i<3;i++)await assert.rejects(assertMp4(mp4Blob(mp4Fixture().filter((_,j)=>i!==j))))})

import {formatReplayAmount,seatAngle,suits,colors,streetNames} from '../../src/hand-replayer/replayPresentation'
test('shared replay presentation preserves BB units and card identity',()=>{assert.equal(formatReplayAmount(6500,1000,'bb'),'6.5 BB');assert.equal(formatReplayAmount(6500,1000,'chips'),(6500).toLocaleString()+' 点');assert.equal(seatAngle(2,2,6),0);assert.equal(suits.h,'♥');assert.equal(colors.d,'#2675d9');assert.equal(streetNames[0],'PREFLOP')})

import {wrapReplayNote,awardPoint,visiblePot,collectionPending,seatLocation} from '../../src/hand-replayer/replayPresentation'
test('video thought note pagination preserves all 500 Unicode characters',()=>{
 const note='思考メモ🃏'.repeat(100)
 const lines=wrapReplayNote(note,line=>Array.from(line).length<=20)
 assert.equal(lines.join(''),note)
 assert.ok(lines.length>7)
 assert.equal(Array.from({length:Math.ceil(lines.length/7)},(_,i)=>lines.slice(i*7,i*7+7)).flat().join(''),note)
 assert.deepEqual(wrapReplayNote('一行目\n\n二行目',()=>true),['一行目','','二行目'])
})
test('shared chip collection, award path and pot accounting',()=>{
 const players=[{paid:10,committed:30},{paid:10,committed:30}]
 assert.equal(collectionPending(players,-1),true)
 assert.equal(visiblePot(players,-1,true),40)
 assert.equal(visiblePot(players,-1,false),60)
 assert.deepEqual(seatLocation(0),{x:50,y:89})
 assert.equal(awardPoint(0,0,130,175).y,0)
 assert.equal(awardPoint(0,.5,130,175).y,87.5)
 assert.equal(awardPoint(0,1,130,175).y,175)
})

import {drawReplayTable,replayTableSummary,type ReplayTableModel} from '../../src/hand-replayer/replayTable'
test('shared renderer draws identical commands from equivalent public and video models',()=>{
 const model:ReplayTableModel={hero:0,button:0,bb:100,unit:'bb',street:3,board:['As','Kd','Qc','2s','3h'],next:-1,label:'CALL',players:[{stack:800,committed:200,paid:100,folded:false,cards:['Ah','Ad']},{stack:800,committed:200,paid:100,folded:false}],result:{awards:[400,0],refunds:[0,0],unresolved:0},collecting:false,paying:true,settled:false}
 const commands=(m:ReplayTableModel)=>{
 const out:unknown[][]=[]
 const gradient={addColorStop:(...args:unknown[])=>out.push(['stop',...args])}
 const ctx=new Proxy({}, {get:(_target,key)=> (...args:unknown[])=>{out.push([String(key),...args]);if(String(key).endsWith('Gradient'))return gradient},set:(_target,key,value)=>{out.push(['set',String(key),value===gradient?'gradient':value]);return true}}) as CanvasRenderingContext2D
 drawReplayTable(ctx,m,.5);return out
 }
 assert.deepEqual(commands(model),commands(JSON.parse(JSON.stringify(model))))
 assert.equal(replayTableSummary(model).pot,'4 BB')
 assert.deepEqual(replayTableSummary(model).players[1].cards,[undefined,undefined])
 const collected=replayTableSummary({...model,collecting:true,paying:false})
 assert.equal(collected.pot,'2 BB')
 assert.equal(collected.players[0].stack,'8 BB')
 const settled=replayTableSummary({...model,paying:false,settled:true})
 assert.equal(settled.pot,'0 BB')
 assert.equal(settled.players[0].stack,'12 BB')
 assert.equal(settled.players[0].net,200)
 assert.equal(settled.players[1].net,-200)
})

import {replaySeatBounds} from '../../src/hand-replayer/replayTable'
test('all 2-9 seat layouts reserve non-overlapping cards and winner labels',()=>{
 for(let count=2;count<=9;count++)for(let hero=0;hero<count;hero++){
  const bounds=Array.from({length:count},(_,i)=>replaySeatBounds(i,hero,count))
  for(let i=0;i<count;i++){
   const a=bounds[i]
   assert.ok(a.left>=0&&a.right<=720&&a.top>=0&&a.bottom<=720,`seat outside canvas: ${count}/${hero}/${i}`)
   for(let j=i+1;j<count;j++){const b=bounds[j];assert.ok(a.right<=b.left||b.right<=a.left||a.bottom<=b.top||b.bottom<=a.top,`seat overlap: ${count}/${hero}/${i}/${j}`)}
  }
 }
})

test('ring game without ante charges only blinds for either persisted ante mode',()=>{
 for(const anteMode of ['bb','each'] as const){
  const c={seats:Array.from({length:6},()=>seat(100)),button:0,hero:0,sb:1,bb:2,ante:0,anteMode}
  const f=begin(c)
  assert.equal(f.label,'BLINDS')
  assert.deepEqual(f.round.players.map(p=>p.committed),[0,1,2,0,0,0])
  assert.equal(f.round.players.reduce((n,p)=>n+(p.antePaid??0),0),0)
  assert.equal(f.round.players.reduce((n,p)=>n+p.stack+p.committed,0),600)
 }
})

import {setupSeatOrder,positionName as setupPositionName} from '../../src/hand-replayer/positions'
import {drawReplaySuit} from '../../src/hand-replayer/replayTable'
test('setup lists HERO first, then preflop position order without moving seat identities',()=>{
 for(let n=2;n<=9;n++)for(let button=0;button<n;button++){
  const order=setupSeatOrder(n,button)
  assert.equal(new Set(order).size,n)
  assert.equal(setupPositionName(n,button,order[0]),n===2?'BTN/SB':n===3?'BTN':'UTG')
  for(let hero=0;hero<n;hero++)assert.deepEqual(setupSeatOrder(n,button,hero),[hero,...order.filter(i=>i!==hero)])
 }
 assert.deepEqual(setupSeatOrder(9,0,7).map(i=>setupPositionName(9,0,i)),['HJ','UTG','UTG+1','UTG+2','LJ','CO','BTN','SB','BB'])
})
test('all four suit marks use vector paths and the same four-colour palette as ranks',()=>{
 for(const suit of ['s','h','d','c']){
  const commands:unknown[][]=[]
  const ctx=new Proxy({}, {get:(_target,key)=>(...args:unknown[])=>{commands.push([String(key),...args])},set:(_target,key,value)=>{commands.push(['set',key,value]);return true}}) as CanvasRenderingContext2D
  drawReplaySuit(ctx,suit,10,20)
  assert.ok(commands.some(c=>c[0]==='moveTo'))
  assert.ok(commands.some(c=>c[0]==='fill'))
  assert.ok(commands.some(c=>c[0]==='set'&&c[1]==='fillStyle'&&c[2]===colors[suit]))
  assert.ok(!commands.some(c=>c[0]==='fillText'))
 }
})

test('7-max LJ HERO with blank BTN and 6000/12000 BB ante begins correctly',()=>{
 const original={seats:Array.from({length:7},(_,i):Seat=>({...seat(0),unknownStack:true,reveal:i===0?'start':'never'})),button:0,hero:0,sb:500,bb:1000,ante:1000,anteMode:'bb' as const}
 const selected=selectSetupHero(original,4)
 assert.equal(selected.seats[0].reveal,'never')
 assert.equal(selected.seats[4].reveal,'start')
 const c=changeBlindBasis(selected,12000)
 assert.equal(c.sb,6000);assert.equal(c.ante,12000)
 c.seats[4]={...c.seats[4],stack:420000,unknownStack:false,cards:['As','Qs']}
 c.seats[1]={...c.seats[1],stack:264000,unknownStack:false,cards:['Ad','Jc']}
 c.seats[0]={...c.seats[0],reveal:'start'} // old stale visibility setting
 assert.throws(()=>begin(c),/Invalid or duplicate cards/)
 const ready=prepareSetup(c)
 assert.equal(ready.seats[0].reveal,'never')
 assert.equal(c.seats[0].reveal,'start') // no mutation of original
 assert.equal(ready.seats[4].reveal,'start')
 const f=begin(ready)
 assert.equal(f.round.next,3);assert.equal(f.round.high,12000)
 assert.equal(f.round.players[1].paid,6000)
 assert.equal(f.round.players[2].committed,24000)
 assert.equal(f.round.players[4].stack,420000)
 assert.equal(f.round.players[1].stack,258000)
})
test('setup rejects partial and duplicate hands with seat-specific errors, permits unknown visible hands',()=>{
 const c={seats:[{...seat(),reveal:'start' as const},{...seat(),reveal:'showdown' as const}],button:0,hero:0,sb:1,bb:2,ante:0,anteMode:'bb' as const}
 assert.doesNotThrow(()=>begin(prepareSetup(c)))
 assert.throws(()=>prepareSetup({...c,seats:[{...c.seats[0],cards:['As']},c.seats[1]]}),/HERO.*2枚/)
 assert.throws(()=>prepareSetup({...c,seats:[{...c.seats[0],cards:['As','Kd']},{...c.seats[1],cards:['As','Qc']}]}),/BB.*重複/)
 assert.throws(()=>prepareSetup({...c,sb:6000}),/SB.*BB以下/)
 assert.equal(changeBlindBasis(c,12000).ante,0)
})
