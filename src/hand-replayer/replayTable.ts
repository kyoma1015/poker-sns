import {formatReplayAmount,seatAngle,streetNames,suitGeometry,colors,tablePalette,seatTitle,visiblePot,type ReplayUnit} from './replayPresentation'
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
export function drawReplaySuit(ctx:CanvasRenderingContext2D,suit:string,x:number,y:number){
 const commands=suitGeometry[suit];if(!commands)return
 ctx.save();ctx.translate(x,y);ctx.beginPath()
 for(const c of commands){
  if(c[0]==='M')ctx.moveTo(c[1],c[2])
  else if(c[0]==='L')ctx.lineTo(c[1],c[2])
  else if(c[0]==='C')ctx.bezierCurveTo(c[1],c[2],c[3],c[4],c[5],c[6])
  else ctx.closePath()
 }
 ctx.fillStyle=colors[suit];ctx.fill();ctx.restore()
}
export function drawReplayTable(ctx:CanvasRenderingContext2D,m:ReplayTableModel,progress=1){
 const t=Math.max(0,Math.min(1,progress)),fmt=(n:number)=>formatReplayAmount(n,m.bb,m.unit),summary=replayTableSummary(m)
 ctx.save()
 const rounded=(x:number,y:number,w:number,h:number,r:number,fill:string|CanvasGradient,stroke?:string,line=1)=>{ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=line;ctx.stroke()}}
 const label=(value:string,x:number,y:number,size=20,color='#fff',maxWidth=680)=>{ctx.fillStyle=color;ctx.font='bold '+size+'px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(value,x,y,maxWidth)}
 const card=(c:string|undefined,x:number,y:number)=>{const g=ctx.createLinearGradient(x-20,y-27,x+20,y+27);g.addColorStop(0,c?'#fff':'#435a70');g.addColorStop(1,c?'#f6f7fa':'#1b2b3a');rounded(x-20,y-27,40,54,6,g,c?'#d8dce4':'#8194a4');const color=c?colors[c[1]]??'#222936':'#e5e7eb';label(c?.[0]??'?',x,y-10,23,color);if(c)drawReplaySuit(ctx,c[1],x,y+13);else label('◆',x,y+13,23,color)}
 // Casino-style stacked clay chips, with bevels, cream edge inlays and a metallic centre ring.
 // The stack is illustrative; the amount badge remains the authoritative wager.
 const chip=(x:number,y:number,amount:number)=>{
  ctx.save()
  const ellipse=(cx:number,cy:number,rx:number,ry:number,fill:string|CanvasGradient,stroke?:string,width=1)=>{ctx.beginPath();ctx.ellipse(cx,cy,rx,ry,0,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke()}}
  ellipse(x+1,y+13,23,9,'#061b18a0')
  for(let layer=0;layer<3;layer++){
   const top=y+5-layer*6
   const edge=ctx.createLinearGradient(x-21,top,x+21,top+7);edge.addColorStop(0,'#54121c');edge.addColorStop(.45,'#a32a39');edge.addColorStop(1,'#461019')
   ellipse(x,top+4,21,11,edge,'#301018',1)
   for(const dx of [-15,-5,5,15]){
    const dy=top+4+Math.sqrt(1-(dx/21)**2)*7
    rounded(x+dx-2,dy-3,4,4,1,'#eee4c9')
   }
   const face=ctx.createRadialGradient(x-6,top-5,1,x,top,23);face.addColorStop(0,'#e16465');face.addColorStop(.55,'#b73343');face.addColorStop(1,'#801c2d')
   ellipse(x,top,21,11,face,'#f3d9b4',1.2)
   for(let i=0;i<8;i++){
    const a=i*Math.PI/4,b=a+.29
    ctx.beginPath();ctx.moveTo(x+Math.cos(a)*20,top+Math.sin(a)*10);ctx.lineTo(x+Math.cos(b)*20,top+Math.sin(b)*10);ctx.lineTo(x+Math.cos(b)*15,top+Math.sin(b)*7);ctx.lineTo(x+Math.cos(a)*15,top+Math.sin(a)*7);ctx.closePath();ctx.fillStyle='#fff0d4';ctx.fill()
   }
   ellipse(x,top,13,6.6,'#a12335','#e9c78e',1)
   if(layer===2){ellipse(x,top,9,4.7,'#762033','#f2d5a5',.8);ctx.beginPath();ctx.moveTo(x,top-3);ctx.lineTo(x+4,top);ctx.lineTo(x,top+3);ctx.lineTo(x-4,top);ctx.closePath();ctx.fillStyle='#f0d7a4';ctx.fill()}
  }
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
