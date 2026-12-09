import type {Frame,HandConfig} from './hand'
import {publicSeat} from './core'
import {positionName} from './positions'
export async function exportVideo(config:HandConfig,frames:Frame[],includeNotes=false,signal?:AbortSignal):Promise<Blob>{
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
 const draw=(f:Frame)=>{
 ctx.fillStyle='#14232b';ctx.fillRect(0,0,720,960)
 ctx.fillStyle='#185542';ctx.beginPath();ctx.ellipse(360,440,275,330,0,0,Math.PI*2);ctx.fill()
 ctx.textAlign='center';ctx.fillStyle='white';ctx.font='bold 30px sans-serif';ctx.fillText('Hand Replayer',360,45)
 ctx.font='24px sans-serif';ctx.fillText(f.label,360,360);ctx.fillText(f.board.join('  '),360,410);ctx.fillText('POT '+f.round.players.reduce((n,p)=>n+p.committed,0),360,460)
 const ended=f.street===3&&f.round.next<0&&f.round.players.filter(p=>!p.folded).length>=2
 f.round.players.forEach((p,i)=>{const a=(i-config.hero)*2*Math.PI/f.round.players.length,x=360-270*Math.sin(a),y=440+300*Math.cos(a);ctx.globalAlpha=p.folded?.45:1;ctx.fillStyle='#24343b';ctx.fillRect(x-64,y-32,128,64);ctx.fillStyle=i===f.round.next?'#ffe4a3':'white';ctx.font='18px sans-serif';ctx.fillText(positionName(config.seats.length,config.button,i),x,y-8);ctx.fillText(p.unknownStack?'?':String(p.stack),x,y+14);ctx.fillText(publicSeat(p,ended).cards?.join(' ')??'■ ■',x,y+48);ctx.globalAlpha=1})
 if(includeNotes&&f.note){ctx.fillStyle='white';ctx.font='18px sans-serif';const chars=Array.from(f.note);for(let i=0;i<Math.min(chars.length,180);i+=30)ctx.fillText(chars.slice(i,i+30).join(''),360,820+i/30*22)}
 }
 draw(frames[0]);recorder.start()
 try{for(const f of frames){signal?.throwIfAborted();draw(f);await new Promise<void>(r=>setTimeout(r,1000));signal?.throwIfAborted();if(recorder.state!=='recording')break}}finally{if(recorder.state!=='inactive')recorder.stop()}
 const blob=await done
 signal?.throwIfAborted()
 const bytes=new Uint8Array(await blob.slice(0,12).arrayBuffer())
 if(!blob.type.startsWith('video/mp4')||String.fromCharCode(...bytes.slice(4,8))!=='ftyp')throw Error('MP4形式を確認できませんでした')
 return blob
 }finally{stream.getTracks().forEach(t=>t.stop())}
}
