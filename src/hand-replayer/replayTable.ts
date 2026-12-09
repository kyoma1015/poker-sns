import {formatReplayAmount,seatAngle,streetNames,suits,colors,tablePalette,seatTitle,visiblePot,type ReplayUnit} from './replayPresentation'
import {positionName} from './positions'
export const TABLE_WIDTH=720
export const TABLE_HEIGHT=720
const cy=354
 // Reserve the entire seat, cards, and two result lines, including 9-max showdown.
 const nineMax=[{x:360,y:600},{x:155,y:550},{x:85,y:380},{x:95,y:205},{x:245,y:100},{x:475,y:100},{x:625,y:205},{x:635,y:380},{x:565,y:550}]
 export function replaySeatPoint(i:number,hero:number,count:number){
  if(count===9)return nineMax[(i-hero+count)%count]
  const angle=seatAngle(i,hero,count)
  return {x:360-263*Math.sin(angle),y:cy+247*Math.cos(angle)}
 }
 export function replaySeatBounds(i:number,hero:number,count:number){
  const {x,y}=replaySeatPoint(i,hero,count)
  return {left:x-72,right:x+72,top:y-30,bottom:y+117}
 }

export type ReplayTablePlayer={stack:number;paid:number;committed:number;folded:boolean;unknownStack?:boolean;name?:string;cards?:string[]}
export type ReplayTableResult={awards:number[];refunds:number[];unresolved:number}
export type ReplayAction={seat:number;label:string;paid:number}
export type ReplayTableModel={players:ReplayTablePlayer[];hero:number;button:number;bb:number;unit:ReplayUnit;street:number;board:string[];next:number;label:string;effect?:ReplayAction;result?:ReplayTableResult|null;collecting:boolean;paying:boolean;settled:boolean}
// Privacy is projected by callers before entering this renderer. It never reads hidden cards or external state.
export function replayTableSummary(m:ReplayTableModel){
 const fmt=(n:number)=>formatReplayAmount(n,m.bb,m.unit)
 const result=m.settled&&m.result?.unresolved===0?m.result:undefined
 return {pot:fmt(result?0:visiblePot(m.players,m.next,m.collecting)),action:m.effect?positionName(m.players.length,m.button,m.effect.seat)+' '+m.effect.label:m.label,players:m.players.map((p,i)=>{
 const award=result?.awards[i]??0,refund=result?.refunds[i]??0
 return {title:seatTitle(positionName(m.players.length,m.button,i),p.name,i===m.hero),stack:p.unknownStack?'? BB':fmt(p.stack+award+refund),cards:p.folded?[]:[p.cards?.[0],p.cards?.[1]],net:result?award+refund-p.committed:undefined,award,paid:m.next>=0||m.collecting?p.paid:0}
 })}
}
export function drawReplayTable(ctx:CanvasRenderingContext2D,m:ReplayTableModel,progress=1){
 const t=Math.max(0,Math.min(1,progress)),fmt=(n:number)=>formatReplayAmount(n,m.bb,m.unit),summary=replayTableSummary(m)
 ctx.save()
 const rounded=(x:number,y:number,w:number,h:number,r:number,fill:string|CanvasGradient,stroke?:string,line=1)=>{ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=line;ctx.stroke()}}
 const label=(value:string,x:number,y:number,size=20,color='#fff',maxWidth=680)=>{ctx.fillStyle=color;ctx.font='bold '+size+'px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(value,x,y,maxWidth)}
 const card=(c:string|undefined,x:number,y:number)=>{const g=ctx.createLinearGradient(x-20,y-27,x+20,y+27);g.addColorStop(0,c?'#fff':'#435a70');g.addColorStop(1,c?'#f6f7fa':'#1b2b3a');rounded(x-20,y-27,40,54,6,g,c?'#d8dce4':'#8194a4');const color=c?colors[c[1]]??'#222936':'#e5e7eb';label(c?.[0]??'?',x,y-10,23,color);label(c?suits[c[1]]??'': '◆',x,y+13,23,color)}
 // Restore the original TableChips SVG casino-chip artwork in the shared canvas.
 const chip=(x:number,y:number,amount:number)=>{
  ctx.save()
  const circle=(cx:number,cy:number,r:number,fill?:string,stroke?:string,width=1,dash:number[]=[] )=>{ctx.beginPath();ctx.arc(cx,cy,r,0,Math.PI*2);if(fill){ctx.fillStyle=fill;ctx.fill()}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.setLineDash(dash);ctx.stroke();ctx.setLineDash([])}}
  ctx.beginPath();ctx.ellipse(x,y+3,14,13,0,0,Math.PI*2);ctx.fillStyle='#74252e';ctx.fill()
  circle(x,y,14,tablePalette.chip,'#f8e9df')
  circle(x,y,11.5,undefined,'#fff4e5',4,[6,6])
  circle(x,y,8,undefined,'#f8e9df')
  rounded(x-53,y+19,106,25,5,'#14232b','#ffffff24')
  label(fmt(amount),x,y+31.5,17,'#ffe4a3',100)
  ctx.restore()
 }
 const shell=ctx.createRadialGradient(360,cy,60,360,cy,580);shell.addColorStop(0,tablePalette.shellLight);shell.addColorStop(1,tablePalette.shellDark);ctx.fillStyle=shell;ctx.fillRect(0,0,TABLE_WIDTH,TABLE_HEIGHT)
 const felt=ctx.createRadialGradient(360,cy,20,360,cy,330);felt.addColorStop(0,tablePalette.feltLight);felt.addColorStop(1,tablePalette.feltDark);ctx.beginPath();ctx.ellipse(360,cy,266,280,0,0,Math.PI*2);ctx.fillStyle=felt;ctx.fill();ctx.strokeStyle=tablePalette.rail;ctx.lineWidth=8;ctx.stroke()
 label(streetNames[m.street]??'',360,cy-85,22,'#d7e3df');label('POT '+summary.pot,360,cy-53,28)
 m.board.forEach((c,i)=>card(c,360+(i-(m.board.length-1)/2)*46,cy))
 label(summary.action,360,cy+60,23,tablePalette.active,360)
 // Draw seats first so moving chips always remain on top.
 m.players.forEach((p,i)=>{
 const {x,y}=replaySeatPoint(i,m.hero,m.players.length),hero=i===m.hero,active=i===m.next,s=summary.players[i]
 ctx.globalAlpha=p.folded?.35:1
 if(active){ctx.shadowColor='#facc15';ctx.shadowBlur=14}
 rounded(x-69,y-30,138,57,9,tablePalette.seat,hero?tablePalette.hero:active?tablePalette.active:tablePalette.inactive,hero||active?3:1.5);ctx.shadowBlur=0
 label(s.title,x,y-13,19,'#fff',128);label(s.stack,x,y+10,23,'#fff',128)
 s.cards.forEach((c,j)=>card(c,x+(j===0?-22:22),y+55));ctx.globalAlpha=1
 if(s.net!==undefined){const net=(s.net>0?'+':'')+fmt(s.net);label(net,x,y+(p.folded?45:89),17,s.net>=0?'#79f2a5':'#ff9292',144);if(s.award>0)label('WIN '+fmt(s.award),x,y+(p.folded?65:108),17,'#ffe4a3',144)}
 })
 m.players.forEach((_p,i)=>{
 const {x,y}=replaySeatPoint(i,m.hero,m.players.length),s=summary.players[i]
 if(s.paid>0){const travel=m.collecting?.42+.58*t:.42*(m.effect?.seat===i?Math.min(1,.4+t*2):1);chip(x+(360-x)*travel,y+(cy-y)*travel,s.paid)}
 if(m.paying&&(m.result?.awards[i]??0)>0){chip(360+(x-360)*t,cy+(y-cy)*t,m.result!.awards[i])}
 })
 ctx.restore()
}
