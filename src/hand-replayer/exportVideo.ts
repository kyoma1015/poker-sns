import {formatReplayAmount,seatAngle,streetNames,suits,colors,type ReplayUnit,tablePalette,wrapReplayNote,visiblePot,collectionPending,COLLECTION_MS,seatTitle,awardPoint} from './replayPresentation'
import {finish,closeStreet,type Frame,type HandConfig} from './hand'
import {publicSeat,replayDelay} from './core'
import {positionName} from './positions'
// Validate container identity, not codec decodability.
export async function assertMp4(blob:Blob):Promise<void>{
 const invalid=()=>Error('MP4形式を確認できませんでした')
 if(blob.type.split(';')[0].trim().toLowerCase()!=='video/mp4'||blob.size<24)throw invalid()
 let offset=0,ftyp=false,media=false,metadata=false
 while(offset<blob.size){
  if(blob.size-offset<8)throw invalid()
  const header=new DataView(await blob.slice(offset,offset+16).arrayBuffer())
  let size=header.getUint32(0),head=8
  const type=String.fromCharCode(...new Uint8Array(header.buffer,4,4))
  if(size===1){if(header.byteLength<16)throw invalid();size=header.getUint32(8)*4294967296+header.getUint32(12);head=16}
  else if(size===0)size=blob.size-offset
  if(!Number.isSafeInteger(size)||size<head||size>blob.size-offset)throw invalid()
  if(offset===0&&type!=='ftyp')throw invalid()
  if(type==='ftyp'){if(ftyp||size<head+8||(size-head-8)%4!==0)throw invalid();ftyp=true}
  if(type==='moov'&&size>head)metadata=true
  if(type==='mdat'&&size>head)media=true
  offset+=size
 }
 if(!ftyp||!media||!metadata)throw invalid()
}
export async function exportVideo(config:HandConfig,frames:Frame[],includeNotes=false,signal?:AbortSignal,unit:ReplayUnit='bb',speed=1):Promise<Blob>{
 signal?.throwIfAborted()
 if(!frames.length||frames.length>500)throw Error('動画化できるハンドがありません')
 const canvas=document.createElement('canvas');canvas.width=1080;canvas.height=1440
 const ctx=canvas.getContext('2d')
 if(!ctx||typeof canvas.captureStream!=='function'||typeof MediaRecorder==='undefined')throw Error('この端末は動画生成に対応していません')
 const mime=['video/mp4;codecs=avc1.420028','video/mp4'].find(t=>MediaRecorder.isTypeSupported(t))
 if(!mime)throw Error('この端末はMP4録画に対応していません')
 const stream=canvas.captureStream(25)
 try{
 const recorder=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:3500000})
 const chunks:Blob[]=[]
 const done=new Promise<Blob>((resolve,reject)=>{recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};recorder.onerror=()=>reject(Error('動画生成に失敗しました'));recorder.onstop=()=>resolve(new Blob(chunks,{type:recorder.mimeType}))})
 void done.catch(()=>{})
 const last=frames[frames.length-1]
 const settlement=last.round.next===-1&&(last.street===3||last.round.players.filter(p=>!p.folded).length===1)?finish(config,last):undefined
 const fmt=(n:number)=>formatReplayAmount(n,config.bb,unit)
 // Render in logical coordinates, independent of recording resolution.
 const W=720,H=960,tableY=374
 ctx.scale(canvas.width/W,canvas.height/H)
 const rounded=(x:number,y:number,w:number,h:number,r:number,fill:string|CanvasGradient,stroke?:string,line=1)=>{ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=line;ctx.stroke()}}
 const label=(value:string,x:number,y:number,size=18,color='#fff',maxWidth=680)=>{ctx.fillStyle=color;ctx.font='bold '+size+'px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(value,x,y,maxWidth)}
 const drawCard=(c:string|undefined,x:number,y:number)=>{
  const g=ctx.createLinearGradient(x-18,y-25,x+18,y+25);g.addColorStop(0,c?'#fff':'#435a70');g.addColorStop(1,c?'#e4e9ef':'#1b2b3a')
  rounded(x-18,y-25,36,50,5,g,c?'#c5ced5':'#8297aa',1)
  label(c?.[0]??'?',x,y-9,19,c?colors[c[1]]??'#222936':'#e5e7eb');label(c?suits[c[1]]:'◆',x,y+12,20,c?colors[c[1]]??'#222936':'#e5e7eb')
 }
 // Wrap without dropping characters, including explicit newlines and long Japanese text.
 const wrapNote=(note:string)=>{ctx.font='20px sans-serif';return wrapReplayNote(note,line=>ctx.measureText(line).width<=636)}
 const notes=frames.map(f=>includeNotes&&f.note?wrapNote(f.note):[])
 const linesPerPage=7
 const notePages=notes.map(lines=>Math.max(1,Math.ceil(lines.length/linesPerPage)))
 const duration=(i:number)=>Math.max(i===frames.length-1&&settlement?3000:0,replayDelay(includeNotes?frames[i].note:'',speed,6,frames[i].label),notes[i].length?notePages[i]*Math.max(2600,Math.ceil(Array.from(frames[i].note??'').length/notePages[i])*90):0)
 const chip=(x:number,y:number,amount:number)=>{ctx.beginPath();ctx.arc(x,y,13,0,Math.PI*2);ctx.fillStyle=tablePalette.chip;ctx.fill();ctx.strokeStyle='#f9e9cf';ctx.lineWidth=3;ctx.setLineDash([5,4]);ctx.stroke();ctx.setLineDash([]);label(fmt(amount),x,y+24,15,'#fff',115)}
 const draw=(f:Frame,previous?:Frame,progress=1,page=0,lines:string[]=[])=>{
  const shell=ctx.createRadialGradient(360,tableY,60,360,tableY,580);shell.addColorStop(0,tablePalette.shellLight);shell.addColorStop(1,tablePalette.shellDark)
  ctx.fillStyle=shell;ctx.fillRect(0,0,W,H)
  const felt=ctx.createRadialGradient(360,tableY,20,360,tableY,330);felt.addColorStop(0,tablePalette.feltLight);felt.addColorStop(1,tablePalette.feltDark)
  ctx.beginPath();ctx.ellipse(360,tableY,266,280,0,0,Math.PI*2);ctx.fillStyle=felt;ctx.fill();ctx.strokeStyle=tablePalette.rail;ctx.lineWidth=8;ctx.stroke()
  const ended=f.street===3&&f.round.next<0&&f.round.players.filter(p=>!p.folded).length>=2
  const result=f===last&&settlement&&settlement.unresolved===0?settlement:undefined
  const collecting=collectionPending(f.round.players,f.round.next)&&progress<COLLECTION_MS/1000
  const payoutStart=collectionPending(f.round.players,f.round.next)?COLLECTION_MS/1000:0
  const paying=!!result&&progress>=payoutStart&&progress<payoutStart+COLLECTION_MS/1000
  const settled=!!result&&progress>=payoutStart+COLLECTION_MS/1000
  const pot=visiblePot(f.round.players,f.round.next,collecting)
  const closed=result?closeStreet(f.round).players:undefined
  label(streetNames[f.street],360,tableY-85,19,'#d7e3df')
  label('POT '+fmt(settled?0:pot),360,tableY-53,25)
  f.board.forEach((c,i)=>drawCard(c,360+(i-(f.board.length-1)/2)*42,tableY))
  label(f.label,360,tableY+59,22,'#e2c38a')
  f.round.players.forEach((p,i)=>{
   const a=seatAngle(i,config.hero,f.round.players.length),x=360-263*Math.sin(a),y=tableY+247*Math.cos(a),hero=i===config.hero,active=i===f.round.next
   ctx.globalAlpha=p.folded?.35:1
   if(active){ctx.shadowColor='#facc15';ctx.shadowBlur=14}
   rounded(x-66,y-30,132,57,9,tablePalette.seat,hero?tablePalette.hero:active?'#e2c38a':tablePalette.inactive,hero||active?3:1.5)
   ctx.shadowBlur=0
   label(seatTitle(positionName(config.seats.length,config.button,i),p.name,hero),x,y-13,15,'#fff',122)
   label(p.unknownStack?'? BB':fmt(p.stack+(settled&&result&&closed?(result.awards[i]??0)+p.committed-closed[i].committed:0)),x,y+10,18,'#fff',122)
   if(!p.folded){const cards=publicSeat(p,ended).cards;drawCard(cards?.[0],x-20,y+54);drawCard(cards?.[1],x+20,y+54)}
   ctx.globalAlpha=1
   if(settled&&result&&result.awards[i]>0)label('WIN '+fmt(result.awards[i]),x,y+88,16,'#ffe4a3',140)
   if(paying&&result&&result.awards[i]>0){const pt=awardPoint(a,(progress-payoutStart)/(COLLECTION_MS/1000),263,247);chip(360+pt.x,tableY+pt.y,result.awards[i])}
   const amount=p.paid,old=previous?.round.players[i]?.paid??0
   if(amount>0&&(f.round.next>=0||collecting)){
    const t=collecting?.42+.58*Math.min(1,progress/.85):.42*(amount>old?Math.min(1,.4+progress*2):1)
    chip(x+(360-x)*t,y+(tableY-y)*t,amount)
   }
  })
  if(lines.length){
   rounded(20,720,680,222,12,tablePalette.note,'#465a60')
   ctx.textAlign='left';ctx.textBaseline='top';ctx.font='bold 18px sans-serif';ctx.fillStyle='#e2c38a';ctx.fillText('思考メモ'+(Math.ceil(lines.length/linesPerPage)>1?'  '+(page+1)+' / '+Math.ceil(lines.length/linesPerPage):''),40,733)
   ctx.fillStyle='#fff';ctx.font='20px sans-serif';lines.slice(page*linesPerPage,(page+1)*linesPerPage).forEach((line,i)=>ctx.fillText(line,40,761+i*24))
  }
 }
 draw(frames[0],undefined,0,0,notes[0]);recorder.start()
 try{for(let i=0;i<frames.length;i++){const start=performance.now();while(true){signal?.throwIfAborted();if(recorder.state!=='recording')throw Error('録画が中断されました');const elapsed=performance.now()-start;const ms=duration(i);draw(frames[i],frames[i-1],elapsed/1000,Math.min(notePages[i]-1,Math.floor(elapsed/ms*notePages[i])),notes[i]);if(elapsed>=ms)break;await new Promise<void>(r=>setTimeout(r,40))}}}finally{if(recorder.state!=='inactive')recorder.stop()}
 const blob=await done
 signal?.throwIfAborted()
 await assertMp4(blob)
 return blob
 }finally{stream.getTracks().forEach(t=>t.stop())}
}
