import {applyAction,startRound,resolveActorStack} from './betting'
import type {Round,Action} from './betting'
import {validateCards} from './core'
import type {Seat} from './core'
import {settlePots} from './showdown'
export type HandConfig={seats:Seat[];button:number;hero:number;sb:number;bb:number;ante:number;anteMode:'bb'|'each'}
export type Frame={round:Round;board:string[];street:number;label:string;note:string; winners?:Record<number,number[]>}
export function begin(c:HandConfig):Frame{
 validateCards(c.seats,[])
 if(c.seats[c.hero]?.unknownStack)throw Error('HEROの開始スタックを入力してください')
 if(!Number.isInteger(c.hero)||c.hero<0||c.hero>=c.seats.length||c.seats.some(s=>s.committed!==0||s.folded||(!s.unknownStack&&s.stack<=0)))throw Error('Invalid starting seats')
 return {round:startRound(c.seats,c.button,c.sb,c.bb,c.ante,c.anteMode),board:[],street:0,label:'BLINDS / ANTE',note:''}
}
export function move(f:Frame,a:Action,target=0,note=''):Frame{
 return {...f,round:applyAction(f.round,a,target),label:a.toUpperCase(),note}
}
export function closeStreet(r:Round):Round{
 if(r.next!==-1)throw Error('Betting remains open')
 const players=r.players.map(p=>({...p}))
 const order=players.map((p,i)=>({i,paid:p.paid})).sort((a,b)=>b.paid-a.paid)
 const excess=order[0].paid-order[1].paid
 if(excess>0){const p=players[order[0].i];p.paid-=excess;p.committed-=excess;p.stack+=excess}
 return {...r,players}
}
export function deal(c:HandConfig,f:Frame,cards:string[]):Frame{
 if(f.street>=3||f.round.players.filter(p=>!p.folded).length<2||cards.length!==(f.street===0?3:1))throw Error('Cannot deal')
 const board=[...f.board,...cards]
 validateCards(c.seats,board)
 const closed=closeStreet(f.round)
 return {round:startRound(closed.players,c.button,c.sb,c.bb,0,c.anteMode,false),board,street:f.street+1,label:['PRE','FLOP','TURN','RIVER'][f.street+1],note:''}
}
export function finish(c:HandConfig,f:Frame){
 if(f.street!==3&&f.round.players.filter(p=>!p.folded).length!==1)throw Error('Hand not finished')
 return settlePots(closeStreet(f.round).players,f.board,c.button,f.winners)
}

export function confirmStartingStack(c:HandConfig,frames:Frame[],initial:number):{config:HandConfig;frames:Frame[]}{
 const last=frames[frames.length-1],i=last?.round.next
 if(!last||i<0||!c.seats[i]?.unknownStack)throw Error('No unknown actor')
 const resolved=resolveActorStack(last.round,initial)
 const config={...c,seats:c.seats.map((p,j)=>j===i?{...p,stack:initial,unknownStack:false}:p)}
 const updated=frames.map((f,k)=>{
  if(k===frames.length-1)return {...f,round:resolved}
  const p=f.round.players[i]
  if(initial<p.committed)throw Error('Invalid historical stack')
  const players=f.round.players.map((q,j)=>j===i?{...q,stack:initial-q.committed,unknownStack:false}:q)
  const pending=f.round.pending.filter(j=>j!==i||players[i].stack>0)
  return {...f,round:{...f.round,players,pending}}
 })
 return {config,frames:updated}
}
