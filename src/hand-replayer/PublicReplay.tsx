import {replayDelay} from './core'
import {formatReplayAmount,streetNames} from './replayPresentation'
import {ReplayTableView} from './ReplayTableView'
import {useEffect,useState} from 'react'
import './replayer.css'
import {actionEffect,useCollection,collectionPending} from './ReplayEffects'
import {supabase} from '../supabase'
type PublicFrame={note?:string;settlement?:{awards:number[];refunds:number[];unresolved:number};bb?:number;street:number;board:string[];hero:number;button:number;next:number;players:{stack:number;unknownStack?:boolean;name?:string;committed:number;folded:boolean;paid:number;cards?:string[]}[];label:string}
export default function PublicReplay({postId}:{postId:string}){
 const [unit,setUnit]=useState<'bb'|'chips'>('bb')
 const [shareStatus,setShareStatus]=useState('')
 const [frames,setFrames]=useState<PublicFrame[]>([])
 const [index,setIndex]=useState(0),[playing,setPlaying]=useState(false)
 useEffect(()=>{
 let generation=0,active=true
 const load=async()=>{const g=++generation;setFrames([]);setIndex(0);setPlaying(false);setShareStatus('')
 const {data,error}=await supabase.rpc('hand_replayer_public_frames',{p_post_id:postId})
 if(active&&g===generation&&!error&&Array.isArray(data))setFrames(data as PublicFrame[])}
 const {data:{subscription}}=supabase.auth.onAuthStateChange(()=>{generation++;setFrames([]);setIndex(0);setPlaying(false);setTimeout(()=>{if(active)void load()},0)})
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
 const canBB=Number.isSafeInteger(bb)&&bb>0
 const fmt=(n:number)=>formatReplayAmount(n,bb,unit)
 const effect=actionEffect(frames[index-1],f)
 return <section className="hr-public" aria-label="ハンドリプレイヤー" style={{color:'white',padding:8,borderRadius:16}}>
 <strong>Hand Replayer · {streetNames[f.street]}</strong>
 <div><button disabled={!canBB} aria-pressed={canBB&&unit==='bb'} onClick={()=>setUnit('bb')}>BB表記</button><button aria-pressed={!canBB||unit==='chips'} onClick={()=>setUnit('chips')}>点表記</button></div><ReplayTableView frame={f} note={typeof f.note==='string'?f.note:undefined} model={{players:f.players,hero:f.hero,button:f.button,bb,unit,street:f.street,board:f.board,next:f.next,label:f.label,effect,result,collecting,paying,settled}}/>{collecting&&<span role="status">チップ回収中…</span>}<input disabled={collecting||paying} aria-label="再生位置" type="range" min={0} max={frames.length-1} value={index} onChange={e=>{setPlaying(false);setIndex(+e.target.value)}}/>
 <button disabled={collecting||paying} onClick={()=>{if(index===frames.length-1)setIndex(0);setPlaying(p=>!p)}}>{playing?'停止':'再生'}</button>
 <button onClick={async()=>{const url=new URL('/post/'+encodeURIComponent(postId),window.location.origin).href;try{if(navigator.share){await navigator.share({title:'Hand Replayer',url});return}await navigator.clipboard.writeText(url);setShareStatus('リンクをコピーしました')}catch(e){if(!(e instanceof DOMException&&e.name==='AbortError'))setShareStatus('共有できませんでした。投稿リンクをご利用ください。')}}}>共有</button>
 {result&&result.unresolved>0&&<p>未確定ポット：{fmt(result.unresolved)}</p>}{settled&&<p>投稿者記録の結果</p>}<a href={'https://twitter.com/intent/tweet?url='+encodeURIComponent(new URL('/post/'+encodeURIComponent(postId),window.location.origin).href)} target="_blank" rel="noopener noreferrer">Xにシェア</a><span role="status">{shareStatus}</span>
 <a href={'/post/'+encodeURIComponent(postId)}>投稿を開く</a></section>
}
