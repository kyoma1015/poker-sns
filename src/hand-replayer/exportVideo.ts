import {formatReplayAmount,seatAngle,streetNames,suits,colors,type ReplayUnit} from './replayPresentation'
import {finish,type Frame,type HandConfig} from './hand'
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
 const canvas=document.createElement('canvas');canvas.width=720;canvas.height=960
 const ctx=canvas.getContext('2d')
 if(!ctx||typeof canvas.captureStream!=='function'||typeof MediaRecorder==='undefined')throw Error('この端末は動画生成に対応していません')
 const mime=['video/mp4;codecs=avc1.42001f','video/mp4'].find(t=>MediaRecorder.isTypeSupported(t))
 if(!mime)throw Error('この端末はMP4録画に対応していません')
 const stream=canvas.captureStream(25)
 try{
 const recorder=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:1500000})
 const chunks:Blob[]=[]
 const done=new Promise<Blob>((resolve,reject)=>{recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};recorder.onerror=()=>reject(Error('動画生成に失敗しました'));recorder.onstop=()=>resolve(new Blob(chunks,{type:recorder.mimeType}))})
 void done.catch(()=>{})
 const last=frames[frames.length-1]
 const settlement=last.round.next===-1&&(last.street===3||last.round.players.filter(p=>!p.folded).length===1)?finish(config,last):undefined
 const fmt=(n:number)=>formatReplayAmount(n,config.bb,unit)
 const drawCard=(c:string|undefined,x:number,y:number)=>{ctx.fillStyle=c?'#f6f7fa':'#26394a';ctx.beginPath();ctx.roundRect(x-18,y-25,36,50,5);ctx.fill();ctx.fillStyle=c?colors[c[1]]??'#222936':'#e5e7eb';ctx.font='bold 20px sans-serif';ctx.fillText(c?.[0]??'?',x,y-3);ctx.fillText(c?suits[c[1]]:'◆',x,y+18)}
 const draw=(f:Frame,previous?:Frame,progress=1)=>{
 ctx.fillStyle='#14232b';ctx.fillRect(0,0,720,960)
 ctx.fillStyle='#185542';ctx.beginPath();ctx.ellipse(360,440,275,330,0,0,Math.PI*2);ctx.fill()
 ctx.textAlign='center';ctx.fillStyle='white';ctx.font='bold 30px sans-serif';ctx.fillText(streetNames[f.street],360,45)
 ctx.font='24px sans-serif';ctx.fillText(f.label,360,360);f.board.forEach((c,i)=>drawCard(c,360+(i-(f.board.length-1)/2)*42,410));ctx.fillText('POT '+fmt(f.round.players.reduce((n,p)=>n+p.committed,0)),360,460)
 const ended=f.street===3&&f.round.next<0&&f.round.players.filter(p=>!p.folded).length>=2
 f.round.players.forEach((p,i)=>{const a=seatAngle(i,config.hero,f.round.players.length),x=360-270*Math.sin(a),y=440+300*Math.cos(a);ctx.globalAlpha=p.folded?.45:1;ctx.fillStyle='#24343b';ctx.fillRect(x-64,y-32,128,64);ctx.fillStyle=i===f.round.next?'#ffe4a3':'white';ctx.font='18px sans-serif';ctx.fillText(positionName(config.seats.length,config.button,i),x,y-8);ctx.fillText(p.unknownStack?'?':fmt(p.stack),x,y+14);if(!p.folded){const cards=publicSeat(p,ended).cards;drawCard(cards?.[0],x-20,y+48);drawCard(cards?.[1],x+20,y+48)};ctx.globalAlpha=1;const amount=p.paid;const old=previous?.round.players[i]?.paid??0;if(amount>0){const t=amount>old?Math.min(1,progress*3):1;const cx=x+(360-x)*.35*t,cy=y+(440-y)*.35*t;ctx.fillStyle='#d9ad53';ctx.beginPath();ctx.arc(cx,cy,12,0,Math.PI*2);ctx.fill();ctx.strokeStyle='#fff0c4';ctx.lineWidth=2;ctx.stroke();ctx.fillStyle='white';ctx.font='bold 16px sans-serif';ctx.fillText(fmt(amount),cx,cy+24)}if(old>0&&amount===0&&previous?.street!==f.street&&progress<.45){const t=progress/.45;ctx.globalAlpha=1-t;ctx.fillStyle='#d9ad53';ctx.beginPath();ctx.arc(x+(360-x)*(.35+.65*t),y+(440-y)*(.35+.65*t),12,0,Math.PI*2);ctx.fill();ctx.globalAlpha=1}})
 if(f===last&&settlement){ctx.fillStyle='#ffe4a3';ctx.font='bold 20px sans-serif';const winners=settlement.awards.flatMap((amount,i)=>amount>0?[positionName(config.seats.length,config.button,i)+' +'+fmt(amount)]:[]);winners.forEach((label,i)=>ctx.fillText(label,360,495+i*22));if(settlement.unresolved>0){ctx.fillStyle='white';ctx.fillText('未確定ポット '+fmt(settlement.unresolved),360,495+winners.length*22)}}
 if(includeNotes&&f.note){ctx.fillStyle='white';ctx.font='18px sans-serif';const chars=Array.from(f.note);for(let i=0;i<Math.min(chars.length,180);i+=30)ctx.fillText(chars.slice(i,i+30).join(''),360,820+i/30*22)}
 }
 draw(frames[0]);recorder.start()
 try{for(let i=0;i<frames.length;i++){const start=performance.now();while(true){signal?.throwIfAborted();if(recorder.state!=='recording')throw Error('録画が中断されました');const elapsed=performance.now()-start;draw(frames[i],frames[i-1],Math.min(1,elapsed/1000));if(elapsed>=(Math.max(i===frames.length-1&&settlement?3000:0,replayDelay(includeNotes?frames[i].note:'',speed,6,frames[i].label))))break;await new Promise<void>(r=>setTimeout(r,40))}}}finally{if(recorder.state!=='inactive')recorder.stop()}
 const blob=await done
 signal?.throwIfAborted()
 await assertMp4(blob)
 return blob
 }finally{stream.getTracks().forEach(t=>t.stop())}
}
