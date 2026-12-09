import type {CSSProperties} from 'react'
const suits:Record<string,string>={s:'♠',h:'♥',d:'♦',c:'♣'}
const colors:Record<string,string>={s:'#f5f5f5',h:'#ff777f',d:'#80b4ff',c:'#6bd69a'}
export function ReplayCard({card}:{card?:string}){return <span className="hr-playing-card" style={{color:card?colors[card[1]]:undefined}}><b>{card?.[0]??'?'}</b><span>{card?suits[card[1]]:'◆'}</span></span>}
type Snapshot={street:number;next:number;label:string;players:{paid:number;stack:number}[]}
export function actionEffect(previous:Snapshot|undefined,current:Snapshot){if(!previous||previous.street!==current.street||previous.next<0||!['FOLD','CHECK','CALL','RAISE','BET','ALL-IN'].includes(current.label))return undefined;const seat=previous.next,a=previous.players[seat],b=current.players[seat];if(!a||!b)return undefined;return {seat,label:current.label==='RAISE'&&previous.street>0&&previous.players.every(p=>p.paid===0)?'BET':current.label,paid:Math.max(0,b.paid-a.paid)}}
export function SeatEffect({label,paid,angle,fmt}:{label:string;paid:number;angle:number;fmt:(n:number)=>string}){return <div className="hr-seat-effect" style={{'--chip-x':(Math.sin(angle)*24)+'px','--chip-y':(-Math.cos(angle)*24)+'px'} as CSSProperties}><span className="hr-action-label">{label}{paid>0?' '+fmt(paid):''}</span>{paid>0&&<span className="hr-flying-chips" aria-hidden="true"><i/><i/><i/></span>}</div>}
