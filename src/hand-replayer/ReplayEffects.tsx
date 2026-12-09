import {useEffect,useState} from 'react'
import type {CSSProperties} from 'react'
const suits:Record<string,string>={s:'♠',h:'♥',d:'♦',c:'♣'}
const colors:Record<string,string>={s:'#222936',h:'#dc354c',d:'#2675d9',c:'#15955c'}
export function ReplayCard({card}:{card?:string}){return <span className={"hr-playing-card"+(card?" hr-face":" hr-back")} style={{color:card?colors[card[1]]:undefined}}><b>{card?.[0]??'?'}</b><span>{card?suits[card[1]]:'◆'}</span></span>}
type Snapshot={street:number;next:number;label:string;players:{paid:number;stack:number}[]}
export function actionEffect(previous:Snapshot|undefined,current:Snapshot){if(!previous||previous.street!==current.street||previous.next<0||!['FOLD','CHECK','CALL','RAISE','BET','ALL-IN'].includes(current.label))return undefined;const seat=previous.next,a=previous.players[seat],b=current.players[seat];if(!a||!b)return undefined;return {seat,label:current.label==='RAISE'&&previous.street>0&&previous.players.every(p=>p.paid===0)?'BET':current.label,paid:Math.max(0,b.paid-a.paid)}}
export function SeatEffect({label,paid,angle,fmt}:{label:string;paid:number;angle:number;fmt:(n:number)=>string}){return <div className={'hr-seat-effect'+(Math.sin(angle)>.15?' hr-effect-right':'')} style={{'--chip-x':(Math.sin(angle)*24)+'px','--chip-y':(-Math.cos(angle)*24)+'px'} as CSSProperties}><span className="hr-action-label">{label}{paid>0?' '+fmt(paid):''}</span></div>}

export function TableChips({paid,angle,collect,animate,fmt}:{paid:number;angle:number;collect:boolean;animate:boolean;fmt:(n:number)=>string}){if(paid<=0)return null;return <div className={'hr-table-chips'+(collect?' hr-collect':animate?' hr-place':'')} style={{'--front-x':(Math.sin(angle)*46)+'px','--front-y':(-Math.cos(angle)*64)+'px','--collect-x':(Math.sin(angle)*105)+'px','--collect-y':(-Math.cos(angle)*165)+'px'} as CSSProperties}><svg aria-hidden="true" width="25" height="25" viewBox="0 0 32 32"><ellipse cx="16" cy="18" rx="14" ry="13" fill="#74252e"/><circle cx="16" cy="15" r="14" fill="#c43b49" stroke="#f8e9df"/><circle cx="16" cy="15" r="11.5" fill="none" stroke="#fff4e5" strokeWidth="4" strokeDasharray="6 6"/><circle cx="16" cy="15" r="8" fill="none" stroke="#f8e9df" strokeWidth="1"/></svg><small>{fmt(paid)}</small></div>}

export const COLLECTION_MS=850
export function collectionPending(players:{paid:number}[],next:number){return next<0&&players.some(p=>p.paid>0)}
export function visiblePot(players:{paid:number;committed:number}[],next:number,collecting:boolean){return players.reduce((n,p)=>n+p.committed-(next>=0||collecting?p.paid:0),0)}
export function useCollection(frame:object|undefined,pending:boolean){
 const [completed,setCompleted]=useState<object>()
 const collecting=!!frame&&pending&&completed!==frame
 useEffect(()=>{if(!pending){const t=setTimeout(()=>setCompleted(undefined),0);return()=>clearTimeout(t)}if(!collecting)return;const t=setTimeout(()=>setCompleted(frame),COLLECTION_MS);return()=>clearTimeout(t)},[frame,collecting,pending])
 return collecting
}
