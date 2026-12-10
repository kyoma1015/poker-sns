import {replayDelay} from './core'
import {formatReplayAmount, type ReplayUnit} from './replayPresentation'
import {ReplayTableView} from './ReplayTableView'
import {useEffect,useRef,useState} from 'react'
import './replayer.css'
import {actionEffect,useCollection,collectionPending} from './ReplayEffects'
import {supabase} from '../supabase'
type PublicFrame={unit?:ReplayUnit;note?:string;settlement?:{awards:number[];refunds:number[];unresolved:number};bb?:number;street:number;board:string[];hero:number;button:number;next:number;players:{stack:number;unknownStack?:boolean;name?:string;committed:number;folded:boolean;paid:number;cards?:string[]}[];label:string}
export default function PublicReplay({postId}:{postId:string}){
 const [expanded,setExpanded]=useState(false)
 const dialogRef=useRef<HTMLDialogElement>(null)
 const closeExpanded=()=>setExpanded(false)
 useEffect(()=>{const dialog=dialogRef.current;if(expanded&&dialog&&!dialog.open)dialog.showModal()},[expanded])
 const [frames,setFrames]=useState<PublicFrame[]>([])
 const [index,setIndex]=useState(0),[playing,setPlaying]=useState(false)
 useEffect(()=>{
 let generation=0,active=true,owner:string|null|undefined=undefined
 const load=async()=>{const g=++generation;setFrames([]);setIndex(0);setPlaying(false);setExpanded(false)
 const {data,error}=await supabase.rpc('hand_replayer_public_frames',{p_post_id:postId})
 if(active&&g===generation&&!error&&Array.isArray(data))setFrames(data as PublicFrame[])}
 const {data:{subscription}}=supabase.auth.onAuthStateChange((event,session)=>{const next=session?.user.id??null;if(next===owner&&event!=='USER_UPDATED'&&event!=='SIGNED_OUT')return;owner=next;const g=++generation;setFrames([]);setIndex(0);setPlaying(false);setExpanded(false);if(next)setTimeout(()=>{if(active&&g===generation)void load()},0)})
 return()=>{active=false;generation++;subscription.unsubscribe()}
 },[postId])
 const f=frames[index]
 const collecting=useCollection(f,!!f&&collectionPending(f.players,f.next))
 const result=f?.settlement
 const paying=useCollection(f,!!result&&result.unresolved===0&&!collecting)
 const settled=!!result&&result.unresolved===0&&!collecting&&!paying
 useEffect(()=>{if(!playing||collecting||paying)return;if(index>=frames.length-1){setPlaying(false);return}const t=setTimeout(()=>setIndex(i=>i+1),replayDelay(frames[index]?.note??'',1,6,frames[index]?.label??''));return()=>clearTimeout(t)},[playing,index,frames.length,collecting,paying])
 if(!f)return null
 const bb=f.bb??0
 const unit:ReplayUnit=f.unit==='chips'?'chips':'bb'
 const fmt=(n:number)=>formatReplayAmount(n,bb,unit)
 const effect=actionEffect(frames[index-1],f)
 const table=<ReplayTableView frame={f} note={typeof f.note==='string'?f.note:undefined} model={{players:f.players,hero:f.hero,button:f.button,bb,unit,street:f.street,board:f.board,next:f.next,label:f.label,effect,result,collecting,paying,settled}}/>
 const controls=<div className="hr-public-controls">
 <input disabled={collecting||paying} aria-label="再生位置" type="range" min={0} max={frames.length-1} value={index} onChange={e=>{setPlaying(false);setIndex(+e.target.value)}}/>
 <div className="hr-public-control-row"><button type="button" disabled={collecting||paying} onClick={()=>{if(index===frames.length-1)setIndex(0);setPlaying(p=>!p)}}>{playing?'停止':'再生'}</button><small>{index+1} / {frames.length}</small></div>
 {collecting&&<span role="status">チップ回収中…</span>}
 {result&&result.unresolved>0&&<p>未確定ポット：{fmt(result.unresolved)}</p>}
 </div>
 return <section className="hr-public" aria-label="ハンドリプレイヤー" onClick={e=>e.stopPropagation()}>
 {expanded?<dialog ref={dialogRef} className="hr-replay-dialog" aria-label="ハンドリプレイヤー拡大表示" onCancel={e=>{e.preventDefault();closeExpanded()}} onClose={closeExpanded} onClick={e=>{if(e.target===e.currentTarget)closeExpanded()}}>
 <div className="hr-replay-expanded"><div className="hr-replay-dialog-bar"><button type="button" aria-label="拡大表示を閉じる" onClick={closeExpanded}>×</button></div>{table}{controls}</div>
 </dialog>:<><button type="button" className="hr-replay-open" aria-label="ハンドリプレイヤーを拡大" onClick={()=>setExpanded(true)}>{table}<span aria-hidden="true" className="hr-replay-expand-icon">⛶</span></button>{controls}</>}
 </section>
}
