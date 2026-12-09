import {useEffect,useState} from 'react'
import './replayer.css'
import {ReplayCard,SeatEffect,actionEffect,TableChips,useCollection,collectionPending,visiblePot} from './ReplayEffects'
import {positionName} from './positions'
import {supabase} from '../supabase'
type PublicFrame={bb?:number;street:number;board:string[];hero:number;button:number;next:number;players:{stack:number;committed:number;folded:boolean;paid:number;cards?:string[]}[];label:string}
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
 useEffect(()=>{if(!playing||collecting)return;if(index>=frames.length-1){setPlaying(false);return}const t=setTimeout(()=>setIndex(i=>i+1),1100);return()=>clearTimeout(t)},[playing,index,frames.length,collecting])
 if(!f)return null
 const bb=f.bb??0
 const canBB=Number.isSafeInteger(bb)&&bb>0
 const fmt=(n:number)=>unit==='bb'&&canBB?Number((n/bb).toFixed(2))+' BB':n.toLocaleString()+' 点'
 const card=(c:string)=><ReplayCard key={c} card={c}/>
 const effect=actionEffect(frames[index-1],f)
 return <section className="hr-public" aria-label="ハンドリプレイヤー" style={{background:'#174c40',color:'white',padding:12,borderRadius:16}}>
 <strong>Hand Replayer · {['PRE','FLOP','TURN','RIVER'][f.street]}</strong>
 <div><button disabled={!canBB} aria-pressed={canBB&&unit==='bb'} onClick={()=>setUnit('bb')}>BB表記</button><button aria-pressed={!canBB||unit==='chips'} onClick={()=>setUnit('chips')}>点表記</button></div><div style={{position:'relative',height:460,maxWidth:420,margin:'auto'}}><div style={{position:'absolute',inset:'42px 28px',borderRadius:'48%',background:'#174c40',border:'5px solid #a58d62'}}/><div style={{position:'absolute',top:'39%',left:0,right:0,textAlign:'center'}}><strong>POT {fmt(visiblePot(f.players,f.next,collecting))}</strong><div>{f.board.map(card)}</div></div>
 {f.players.map((p,i)=>{const angle=(i-f.hero)*2*Math.PI/f.players.length;return <div key={i} style={{position:'absolute',left:(50-39*Math.sin(angle))+'%',top:(50+39*Math.cos(angle))+'%',transform:'translate(-50%,-50%)',background:'#24343b',borderRadius:8,fontSize:11,minWidth:62,textAlign:'center',opacity:p.folded?.4:1,border:i===f.hero?'2px solid #38bdf8':i===f.next?'1px solid gold':'1px solid #ffffff44',boxShadow:i===f.next?'0 0 0 2px #facc15, 0 0 12px #facc1599':undefined,padding:5,transition:'opacity 180ms ease, border-color 180ms ease'}}>{positionName(f.players.length,f.button,i)+(i===f.hero?' · HERO':'')} · {fmt(p.stack)}<div className="hr-card-pair">{!p.folded&&(p.cards?.map(card)??'🂠 🂠')}</div>{effect?.seat===i&&<SeatEffect key={index} label={effect.label} paid={effect.paid} angle={angle} fmt={fmt}/>}<TableChips key={index+':'+i} paid={f.next<0&&!collecting?0:p.paid} angle={angle} collect={collecting} animate={effect?.seat===i} fmt={fmt}/></div>})}</div>
 <p>{effect?positionName(f.players.length,f.button,effect.seat)+' '+effect.label:f.label}</p>{collecting&&<span role="status">チップ回収中…</span>}<input disabled={collecting} aria-label="再生位置" type="range" min={0} max={frames.length-1} value={index} onChange={e=>{setPlaying(false);setIndex(+e.target.value)}}/>
 <button disabled={collecting} onClick={()=>{if(index===frames.length-1)setIndex(0);setPlaying(p=>!p)}}>{playing?'停止':'再生'}</button>
 <button onClick={async()=>{const url=new URL('/post/'+encodeURIComponent(postId),window.location.origin).href;try{if(navigator.share){await navigator.share({title:'Hand Replayer',url});return}await navigator.clipboard.writeText(url);setShareStatus('リンクをコピーしました')}catch(e){if(!(e instanceof DOMException&&e.name==='AbortError'))setShareStatus('共有できませんでした。投稿リンクをご利用ください。')}}}>共有</button>
 <span role="status">{shareStatus}</span>
 <a href={'/post/'+encodeURIComponent(postId)}>投稿を開く</a></section>
}
