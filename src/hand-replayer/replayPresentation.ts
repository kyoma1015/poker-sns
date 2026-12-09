export type ReplayUnit='bb'|'chips'
export const suits:Record<string,string>={s:'♠',h:'♥',d:'♦',c:'♣'}
export const colors:Record<string,string>={s:'#222936',h:'#dc354c',d:'#2675d9',c:'#15955c'}
export function formatReplayAmount(n:number,bb:number,unit:ReplayUnit){return unit==='bb'&&Number.isSafeInteger(bb)&&bb>0?Number((n/bb).toFixed(2))+' BB':n.toLocaleString()+' 点'}
export function seatAngle(i:number,hero:number,count:number){return (i-hero)*2*Math.PI/count}
export const streetNames=['PREFLOP','FLOP','TURN','RIVER']

export const tablePalette={shellLight:'#253b43',shellDark:'#10171f',feltLight:'#246650',feltDark:'#10392e',rail:'#a58d62',seat:'#24343b',hero:'#38bdf8',active:'#e2c38a',inactive:'#78918b',note:'#203239',chip:'#c43b49'} as const
export const COLLECTION_MS=850
export const seatLocation=(angle:number)=>({x:50-39*Math.sin(angle),y:50+39*Math.cos(angle)})
export function visiblePot(players:{paid:number;committed:number}[],next:number,collecting:boolean){return players.reduce((n,p)=>n+p.committed-(next>=0||collecting?p.paid:0),0)}
export function collectionPending(players:{paid:number}[],next:number){return next<0&&players.some(p=>p.paid>0)}
export function seatTitle(position:string,name:string|undefined,hero:boolean){return position+(name?' · '+name:hero?' · HERO':'')}
export function wrapReplayNote(note:string,fits:(line:string)=>boolean):string[]{
 const lines:string[]=[]
 for(const paragraph of note.split(/\r?\n/)){let line='';for(const ch of Array.from(paragraph)){if(line&&!fits(line+ch)){lines.push(line);line=''}line+=ch}lines.push(line)}
 return lines
}
export function awardPoint(angle:number,progress:number,radiusX:number,radiusY:number){const t=Math.max(0,Math.min(1,progress));return {x:-Math.sin(angle)*radiusX*t,y:Math.cos(angle)*radiusY*t}}
