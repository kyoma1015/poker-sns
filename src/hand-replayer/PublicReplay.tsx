import {useEffect,useState} from 'react'
import {supabase} from '../supabase'
type PublicFrame={street:number;board:string[];hero:number;button:number;next:number;players:{stack:number;committed:number;folded:boolean;paid:number;cards?:string[]}[];label:string}
export default function PublicReplay({postId}:{postId:string}){
 const [frames,setFrames]=useState<PublicFrame[]>([])
 const [index,setIndex]=useState(0),[playing,setPlaying]=useState(false)
 useEffect(()=>{
 let generation=0,active=true
 const load=async()=>{const g=++generation;setFrames([]);setIndex(0);setPlaying(false)
 const {data,error}=await supabase.rpc('hand_replayer_public_frames',{p_post_id:postId})
 if(active&&g===generation&&!error&&Array.isArray(data))setFrames(data as PublicFrame[])}
 const {data:{subscription}}=supabase.auth.onAuthStateChange(()=>{generation++;setFrames([]);setIndex(0);setPlaying(false);setTimeout(()=>{if(active)void load()},0)})
 return()=>{active=false;generation++;subscription.unsubscribe()}
 },[postId])
 useEffect(()=>{if(!playing)return;if(index>=frames.length-1){setPlaying(false);return}const t=setTimeout(()=>setIndex(i=>i+1),1100);return()=>clearTimeout(t)},[playing,index,frames.length])
 const f=frames[index]
 if(!f)return null
 const card=(c:string)=><span key={c} style={{background:'white',color:({s:'#20252d',h:'#dc3545',d:'#2463d9',c:'#16864b'} as Record<string,string>)[c[1]],padding:4,borderRadius:4,margin:2}}>{c[0]+({s:'♠',h:'♥',d:'♦',c:'♣'} as Record<string,string>)[c[1]]}</span>
 return <section aria-label="ハンドリプレイヤー" style={{background:'#174c40',color:'white',padding:12,borderRadius:16}}>
 <strong>Hand Replayer · {['PRE','FLOP','TURN','RIVER'][f.street]}</strong>
 <p>POT {f.players.reduce((n,p)=>n+p.committed,0)}</p><div>{f.board.map(card)}</div>
 <div style={{display:'grid',gridTemplateColumns:'repeat(3,minmax(0,1fr))',gap:6}}>{f.players.map((p,i)=><div key={i} style={{opacity:p.folded?.4:1,border:i===f.next?'1px solid gold':'1px solid #ffffff44',padding:5}}>{i===f.hero?'HERO':'Seat '+(i+1)} · {p.stack}<div>{p.cards?.map(card)??'🂠 🂠'}</div></div>)}</div>
 <p>{f.label}</p><input aria-label="再生位置" type="range" min={0} max={frames.length-1} value={index} onChange={e=>{setPlaying(false);setIndex(+e.target.value)}}/>
 <button onClick={()=>{if(index===frames.length-1)setIndex(0);setPlaying(p=>!p)}}>{playing?'停止':'再生'}</button>
 <a href={'/post/'+encodeURIComponent(postId)}>投稿を開く</a></section>
}
