import {type ReplayUnit,tablePalette,wrapReplayNote,collectionPending,COLLECTION_MS} from './replayPresentation'
import {drawReplayTable,type ReplayTableModel} from './replayTable'
import {finish,closeStreet,type Frame,type HandConfig} from './hand'
import {publicSeat,replayDelay} from './core'
// The same video-table entry point is exercised by native-canvas parity QA.
export function drawReplayVideoTable(ctx:CanvasRenderingContext2D,model:ReplayTableModel,progress:number){
 ctx.fillStyle=tablePalette.shellDark;ctx.fillRect(0,0,720,960)
 drawReplayTable(ctx,model,progress)
}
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
 const W=720,H=960
 ctx.scale(canvas.width/W,canvas.height/H)
 const rounded=(x:number,y:number,w:number,h:number,r:number,fill:string,stroke:string)=>{ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fillStyle=fill;ctx.fill();ctx.strokeStyle=stroke;ctx.lineWidth=1;ctx.stroke()}
 // Wrap without dropping characters, including explicit newlines and long Japanese text.
 const wrapNote=(note:string)=>{ctx.font='20px sans-serif';return wrapReplayNote(note,line=>ctx.measureText(line).width<=636)}
 const notes=frames.map(f=>includeNotes&&f.note?wrapNote(f.note):[])
 const linesPerPage=7
 const notePages=notes.map(lines=>Math.max(1,Math.ceil(lines.length/linesPerPage)))
 const duration=(i:number)=>(collectionPending(frames[i].round.players,frames[i].round.next)?COLLECTION_MS:0)+(i===frames.length-1&&settlement?.unresolved===0?COLLECTION_MS:0)+Math.max(i===frames.length-1&&settlement?3000:0,replayDelay(includeNotes?frames[i].note:'',speed,6,frames[i].label),notes[i].length?notePages[i]*Math.max(2600,Math.ceil(Array.from(frames[i].note??'').length/notePages[i])*90):0)
 const draw=(f:Frame,previous?:Frame,elapsed=0,page=0,lines:string[]=[])=>{
  const ended=f.street===3&&f.round.next<0&&f.round.players.filter(p=>!p.folded).length>=2
  const result=f===last&&settlement?{...settlement,refunds:f.round.players.map((p,i)=>p.committed-closeStreet(f.round).players[i].committed)}:undefined
  const collectMs=collectionPending(f.round.players,f.round.next)?COLLECTION_MS:0
  const payMs=result?.unresolved===0?COLLECTION_MS:0
  const collecting=elapsed<collectMs,paying=payMs>0&&elapsed>=collectMs&&elapsed<collectMs+payMs,settled=payMs>0&&elapsed>=collectMs+payMs
  const effect=previous&&previous.street===f.street&&previous.round.next>=0&&['FOLD','CHECK','CALL','RAISE','BET','ALL-IN'].includes(f.label)?{seat:previous.round.next,label:f.label==='RAISE'&&previous.street>0&&previous.round.players.every(p=>p.paid===0)?'BET':f.label,paid:Math.max(0,f.round.players[previous.round.next].paid-previous.round.players[previous.round.next].paid)}:undefined
  const progress=collecting?elapsed/COLLECTION_MS:paying?(elapsed-collectMs)/COLLECTION_MS:elapsed/350
  drawReplayVideoTable(ctx,{players:f.round.players.map(p=>({...publicSeat(p,ended),paid:p.paid})),hero:config.hero,button:config.button,bb:config.bb,unit,street:f.street,board:f.board,next:f.round.next,label:f.label,effect,result,collecting,paying,settled},progress)
  if(lines.length){
   rounded(20,720,680,222,12,tablePalette.note,'#465a60')
   ctx.textAlign='left';ctx.textBaseline='top';ctx.font='bold 18px sans-serif';ctx.fillStyle='#e2c38a';ctx.fillText('思考メモ'+(Math.ceil(lines.length/linesPerPage)>1?'  '+(page+1)+' / '+Math.ceil(lines.length/linesPerPage):''),40,733)
   ctx.fillStyle='#fff';ctx.font='20px sans-serif';lines.slice(page*linesPerPage,(page+1)*linesPerPage).forEach((line,i)=>ctx.fillText(line,40,761+i*24))
  }
 }
 draw(frames[0],undefined,0,0,notes[0]);recorder.start()
 try{for(let i=0;i<frames.length;i++){const start=performance.now();while(true){signal?.throwIfAborted();if(recorder.state!=='recording')throw Error('録画が中断されました');const elapsed=performance.now()-start;const ms=duration(i);draw(frames[i],frames[i-1],elapsed,Math.min(notePages[i]-1,Math.floor(elapsed/ms*notePages[i])),notes[i]);if(elapsed>=ms)break;await new Promise<void>(r=>setTimeout(r,40))}}}finally{if(recorder.state!=='inactive')recorder.stop()}
 const blob=await done
 signal?.throwIfAborted()
 await assertMp4(blob)
 return blob
 }finally{stream.getTracks().forEach(t=>t.stop())}
}
