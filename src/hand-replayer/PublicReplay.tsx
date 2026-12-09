import {replayDelay} from './core'
import {formatReplayAmount,seatAngle,streetNames,seatLocation,seatTitle,tablePalette,awardPoint} from './replayPresentation'
import {useEffect,useState} from 'react'
import './replayer.css'
import {ReplayCard,SeatEffect,actionEffect,TableChips,useCollection,collectionPending,visiblePot} from './ReplayEffects'
import {positionName} from './positions'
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
 const card=(c:string)=><ReplayCard key={c} card={c}/>
 const effect=actionEffect(frames[index-1],f)
 return <section className="hr-public" aria-label="ハンドリプレイヤー" style={{color:'white',padding:8,borderRadius:16}}>
 <strong>Hand Replayer · {streetNames[f.street]}</strong>
 <div><button disabled={!canBB} aria-pressed={canBB&&unit==='bb'} onClick={()=>setUnit('bb')}>BB表記</button><button aria-pressed={!canBB||unit==='chips'} onClick={()=>setUnit('chips')}>点表記</button></div><div className="hr-table-shell" style={{borderRadius:18,padding:8,textAlign:'center'}}><div style={{position:'relative',height:460,maxWidth:420,margin:'auto'}}><div className="hr-felt" style={{position:'absolute',inset:'42px 28px',borderRadius:'48%'}}/><div style={{position:'absolute',top:'39%',left:0,right:0,textAlign:'center'}}><small>{streetNames[f.street]}</small><div style={{fontWeight:800}}>POT {fmt(settled?0:visiblePot(f.players,f.next,collecting))}</div><div style={{display:'flex',justifyContent:'center',gap:2}}>{f.board.map(card)}</div><p style={{color:'#e2c38a'}}>{effect?positionName(f.players.length,f.button,effect.seat)+' '+effect.label:f.label}</p></div>
 {f.players.map((p,i)=>{const angle=seatAngle(i,f.hero,f.players.length);return <div key={i} style={{position:'absolute',left:seatLocation(angle).x+'%',top:seatLocation(angle).y+'%',transform:'translate(-50%,-50%)',background:tablePalette.seat,borderRadius:8,fontSize:11,minWidth:62,textAlign:'center',opacity:p.folded?.4:1,border:i===f.hero?'2px solid #38bdf8':i===f.next?'1px solid gold':'1px solid #ffffff44',boxShadow:i===f.next?'0 0 0 2px #facc15, 0 0 12px #facc1599':undefined,padding:5,transition:'opacity 180ms ease, border-color 180ms ease'}}>{seatTitle(positionName(f.players.length,f.button,i),p.name,i===f.hero)} · {p.unknownStack?'? BB':fmt(p.stack+(settled&&result?result.awards[i]+result.refunds[i]:0))}<div className="hr-card-pair">{!p.folded&&(p.cards?.map(card)??[<ReplayCard key={0}/>,<ReplayCard key={1}/>])}</div>{settled&&result&&<span className={'hr-net '+(result.awards[i]+result.refunds[i]-p.committed>=0?'hr-positive':'hr-negative')}>{result.awards[i]+result.refunds[i]-p.committed>0?'+':''}{canBB?Number(((result.awards[i]+result.refunds[i]-p.committed)/bb).toFixed(2))+' BB':(result.awards[i]+result.refunds[i]-p.committed)+' 点'}{result.awards[i]>0&&<b> WIN {fmt(result.awards[i])}</b>}</span>}{effect?.seat===i&&!settled&&!paying&&<SeatEffect key={index} label={effect.label} paid={effect.paid} angle={angle} fmt={fmt}/>}<TableChips key={index+':'+i} paid={f.next<0&&!collecting?0:p.paid} angle={angle} collect={collecting} animate={effect?.seat===i} fmt={fmt}/></div>})}{paying&&result?.awards.map((award,i)=>{const angle=seatAngle(i,f.hero,f.players.length);return award>0?<div key={i} className="hr-award" style={{'--award-x':awardPoint(angle,1,130,175).x+'px','--award-y':awardPoint(angle,1,130,175).y+'px'} as import('react').CSSProperties}><svg aria-hidden="true" width="25" height="25" viewBox="0 0 32 32"><circle cx="16" cy="16" r="14" fill="#c43b49" stroke="#fff"/><circle cx="16" cy="16" r="11" fill="none" stroke="#fff" strokeWidth="4" strokeDasharray="6 6"/></svg>{fmt(award)}</div>:null})}</div>
 {typeof f.note==='string'&&f.note&&<div style={{background:tablePalette.note,padding:10,marginTop:8,whiteSpace:'pre-wrap',textAlign:'left'}}>💭 {f.note}</div>}</div>{collecting&&<span role="status">チップ回収中…</span>}<input disabled={collecting||paying} aria-label="再生位置" type="range" min={0} max={frames.length-1} value={index} onChange={e=>{setPlaying(false);setIndex(+e.target.value)}}/>
 <button disabled={collecting||paying} onClick={()=>{if(index===frames.length-1)setIndex(0);setPlaying(p=>!p)}}>{playing?'停止':'再生'}</button>
 <button onClick={async()=>{const url=new URL('/post/'+encodeURIComponent(postId),window.location.origin).href;try{if(navigator.share){await navigator.share({title:'Hand Replayer',url});return}await navigator.clipboard.writeText(url);setShareStatus('リンクをコピーしました')}catch(e){if(!(e instanceof DOMException&&e.name==='AbortError'))setShareStatus('共有できませんでした。投稿リンクをご利用ください。')}}}>共有</button>
 {result&&result.unresolved>0&&<p>未確定ポット：{fmt(result.unresolved)}</p>}{settled&&<p>投稿者記録の結果</p>}<a href={'https://twitter.com/intent/tweet?url='+encodeURIComponent(new URL('/post/'+encodeURIComponent(postId),window.location.origin).href)} target="_blank" rel="noopener noreferrer">Xにシェア</a><span role="status">{shareStatus}</span>
 <a href={'/post/'+encodeURIComponent(postId)}>投稿を開く</a></section>
}
