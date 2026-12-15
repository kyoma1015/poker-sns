import {applyAction,startRound} from './betting'
import type {Round,Action} from './betting'
import {validateCards} from './core'
import type {Seat} from './core'
import {settlePots} from './showdown'
import {positionName} from './positions'
export type HandConfig={seats:Seat[];button:number;hero:number;sb:number;bb:number;ante:number;anteMode:'bb'|'each'}
export type Frame={round:Round;board:string[];street:number;label:string;note:string; winners?:Record<number,number[]>}
/** Keep the former HERO's explicit known-card visibility, but never require unknown cards. */
export function selectSetupHero(c:HandConfig,hero:number):HandConfig{
 if(!Number.isInteger(hero)||hero<0||hero>=c.seats.length)throw Error('HEROのポジションが不正です')
 if(hero===c.hero)return c
 return {...c,hero,seats:c.seats.map((s,i)=>i===hero?{...s,reveal:'start'}:i===c.hero&&(s.cards?.length??0)===0?{...s,reveal:'never'}:s)}
}
/** Blind entry is in chips, with relative amounts retained when the BB basis changes. */
export function changeBlindBasis(c:HandConfig,bb:number):HandConfig{
 if(!Number.isSafeInteger(bb)||bb<=0)return c
 const sb=Math.max(1,Math.round(c.sb/c.bb*bb)),ante=Math.round(c.ante/c.bb*bb)
 if(!Number.isSafeInteger(sb)||!Number.isSafeInteger(ante))return c
 return {...c,bb,sb,ante}
}
/** Normalize only empty hands; never silently discard partial, invalid or duplicate cards. */
export function prepareSetup(c:HandConfig):HandConfig{
 const seen=new Map<string,string>()
 const seats=c.seats.map((s,i)=>{
  const pos=positionName(c.seats.length,c.button,i)+(i===c.hero?'（HERO）':'')
  const cards=s.cards??[]
  if(cards.length===0)return {...s,reveal:'never' as const}
  if(cards.length!==2)throw Error(pos+'：ハンドは2枚入力するか、両方を解除してください。')
  for(const card of cards){
   if(!/^[AKQJT2-9][shdc]$/.test(card))throw Error(pos+'：不正なカードです。')
   const previous=seen.get(card)
   if(previous)throw Error(pos+'：'+card+' が '+previous+' と重複しています。')
   seen.set(card,pos)
  }
  return s
 })
 if(!Number.isSafeInteger(c.sb)||c.sb<=0||c.sb>c.bb)throw Error('SBは1点以上、BB以下の点数を入力してください。')
 if(!Number.isSafeInteger(c.ante)||c.ante<0)throw Error('アンティ額を確認してください。')
 validateCards(seats,[])
 return {...c,seats}
}
export function begin(c:HandConfig):Frame{
 validateCards(c.seats,[])
 if(c.seats[c.hero]?.unknownStack)throw Error('HEROの開始スタックを入力してください')
 if(!Number.isInteger(c.hero)||c.hero<0||c.hero>=c.seats.length||c.seats.some(s=>s.committed!==0||s.folded||(!s.unknownStack&&s.stack<=0)))throw Error('Invalid starting seats')
 return {round:startRound(c.seats,c.button,c.sb,c.bb,c.ante,c.anteMode),board:[],street:0,label:c.ante===0?'BLINDS':'BLINDS / ANTE',note:''}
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
 if(!Number.isSafeInteger(initial)||initial<=0)throw Error('Invalid starting stack')
 const config={...c,seats:c.seats.map((p,j)=>j===i?{...p,stack:initial,unknownStack:false}:p)}
 // Rebuild from actual forced payments; never patch historical accounting in place.
 const updated:Frame[]=[begin(config)]
 for(let k=1;k<frames.length;k++){
  const before=frames[k-1],recorded=frames[k],current=updated[k-1]
  let next:Frame
  if(recorded.street===before.street+1){
   next=deal(config,current,recorded.board.slice(before.board.length))
  }else{
   const actor=before.round.next
   if(actor<0||current.round.next!==actor)throw Error('スタック確定で過去の行動順が変わります。設定に戻って開始スタックを入力してください')
   const action=recorded.label.toLowerCase() as Action
   next=move(current,action,recorded.round.players[actor].paid,recorded.note)
   if(next.round.players[actor].paid!==recorded.round.players[actor].paid)throw Error('スタック確定で過去の支払い額が変わります')
  }
  updated.push({...next,note:recorded.note})
 }
 return {config,frames:updated}
}
