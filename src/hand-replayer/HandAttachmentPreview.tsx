import {useState} from 'react'
import {ReplayTableView} from './ReplayTableView'
import {projectFrame,type DraftPayload} from './persistence'
import {finish,closeStreet} from './hand'
export default function HandAttachmentPreview({payload}:{payload:DraftPayload}){
 const [index,setIndex]=useState(0)
 const frames=payload.frames,c=payload.config
 const i=Math.min(index,frames.length-1),f=frames[i]
 if(!f)return null
 const projected=projectFrame(f,c.hero,c.button,false)
 const ended=f.round.next<0&&(f.street===3||f.round.players.filter(p=>!p.folded).length===1)
 const result=ended?{...finish(c,f),refunds:f.round.players.map((p,j)=>p.committed-closeStreet(f.round).players[j].committed)}:undefined
 return <div aria-label="添付ハンドの卓プレビュー" style={{maxWidth:340,margin:'10px auto'}}>
 <ReplayTableView frame={f} model={{...projected,bb:c.bb,unit:payload.unit==='chips'?'chips':'bb',collecting:false,paying:false,settled:result?.unresolved===0,result}}/>
 <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',gap:6,marginTop:6}}><button type="button" disabled={i<=0} onClick={()=>setIndex(i-1)}>‹</button><small>{i+1}/{frames.length} · 投稿時の公開カード</small><button type="button" disabled={i>=frames.length-1} onClick={()=>setIndex(i+1)}>›</button></div>
 </div>
}
