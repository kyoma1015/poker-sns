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

/** Font-independent suit outlines, in a 20×20 coordinate space centred on the suit. */
export type SuitCommand=['M'|'L',number,number]|['C',number,number,number,number,number,number]|['Z']
export const suitGeometry:Record<string,SuitCommand[]>={
 s:[['M',0,-10],['C',-2,-6,-10,-2,-10,3],['C',-10,9,-3,10,0,5],['C',0,8,-2,10,-4,10],['L',4,10],['C',2,10,0,8,0,5],['C',3,10,10,9,10,3],['C',10,-2,2,-6,0,-10],['Z']],
 h:[['M',0,10],['C',-3,6,-10,2,-10,-3],['C',-10,-9,-3,-12,0,-5],['C',3,-12,10,-9,10,-3],['C',10,2,3,6,0,10],['Z']],
 d:[['M',0,-10],['L',9,0],['L',0,10],['L',-9,0],['Z']],
 c:[['M',0,-10],['C',-6,-10,-8,-3,-4,-1],['C',-11,-4,-13,7,-6,8],['C',-3,9,-1,7,0,4],['C',0,7,-2,10,-4,10],['L',4,10],['C',2,10,0,7,0,4],['C',1,7,3,9,6,8],['C',13,7,11,-4,4,-1],['C',8,-3,6,-10,0,-10],['Z']]
}
export function suitPathD(suit:string){return (suitGeometry[suit]??[]).map(c=>c.join(' ')).join(' ')}
