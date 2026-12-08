import {useEffect,useState} from 'react'
import {begin,move,deal,finish} from './hand'
import type {Frame,HandConfig} from './hand'
import type {Action} from './betting'
import type {Reveal} from './core'
import {replayDelay,publicSeat} from './core'
const deck=[...'shdc'].flatMap(s=>[...'AKQJT98765432'].map(r=>r+s))
const suits:Record<string,string>={s:'♠',h:'♥',d:'♦',c:'♣'}
const colors:Record<string,string>={s:'#20252d',h:'#dc3545',d:'#2463d9',c:'#16864b'}
function Card({card}:{card?:string}){return <span style={{display:'inline-block',background:card?'#fff':'#294b50',color:card?colors[card[1]]:'#fff',padding:8,borderRadius:5,fontWeight:700,minWidth:32,textAlign:'center'}}>{card?card[0]+suits[card[1]]:'?'}</span>}
const initial=(n=6):HandConfig=>({seats:Array.from({length:n},(_,i)=>({stack:40000,committed:0,folded:false,reveal:i===0?'start':'never'})),button:0,hero:0,sb:500,bb:1000,ante:1000,anteMode:'bb'})
export default function HandReplayer(){
 const [config,setConfig]=useState<HandConfig>(()=>initial())
 const [frames,setFrames]=useState<Frame[]>([])
 const [index,setIndex]=useState(0),[watch,setWatch]=useState(false),[playing,setPlaying]=useState(false)
 const [note,setNote]=useState(''),[amount,setAmount]=useState(2500),[board,setBoard]=useState<string[]>([]),[error,setError]=useState('')
 const [speed,setSpeed]=useState(1)
 const [result,setResult]=useState('')
 const f=frames[watch?index:frames.length-1]
 const run=(fn:()=>void)=>{try{fn();setError('')}catch(e){setError(e instanceof Error?e.message:String(e))}}
 useEffect(()=>{if(!playing||!watch||!f)return;if(index>=frames.length-1){setPlaying(false);return}const t=setTimeout(()=>setIndex(i=>i+1),replayDelay(f.note,speed));return()=>clearTimeout(t)},[playing,watch,index,frames,f,speed])
 const patchSeat=(i:number,patch:Partial<HandConfig['seats'][number]>)=>setConfig(c=>({...c,seats:c.seats.map((s,j)=>i===j?{...s,...patch}:s)}))
 const pot=f?.round.players.reduce((n,p)=>n+p.committed,0)??0
 const ended=!!f&&f.round.next<0&&(f.street===3||f.round.players.filter(p=>!p.folded).length===1)
 const actor=f&&f.round.next>=0?f.round.players[f.round.next]:undefined
 const used=config.seats.flatMap(s=>s.cards??[])
 return <section style={{maxWidth:620,margin:'auto',padding:12}}>
 <h2>Hand Replayer</h2>
 {!frames.length?<><label>人数 <select value={config.seats.length} onChange={e=>setConfig(initial(+e.target.value))}>{Array.from({length:8},(_,i)=><option key={i}>{i+2}</option>)}</select></label>
 <label> Hero <select value={config.hero} onChange={e=>setConfig(c=>({...c,hero:+e.target.value}))}>{config.seats.map((_,i)=><option key={i} value={i}>Seat {i+1}</option>)}</select></label>
 <label> BTN <select value={config.button} onChange={e=>setConfig(c=>({...c,button:+e.target.value}))}>{config.seats.map((_,i)=><option key={i} value={i}>Seat {i+1}</option>)}</select></label>
 {(['sb','bb','ante'] as const).map(k=><label key={k} style={{display:'block'}}>{k.toUpperCase()} <input type="number" value={config[k]} onChange={e=>setConfig(c=>({...c,[k]:+e.target.value}))}/></label>)}
 <label>アンティ <select value={config.anteMode} onChange={e=>setConfig(c=>({...c,anteMode:e.target.value as 'bb'|'each'}))}><option value="bb">BBアンティ</option><option value="each">全員</option></select></label>
 {config.seats.map((s,i)=><fieldset key={i}><legend>Seat {i+1}{i===config.hero?' HERO':''}</legend><input aria-label="開始スタック" type="number" value={s.stack} onChange={e=>patchSeat(i,{stack:+e.target.value})}/><select aria-label="公開設定" value={s.reveal} onChange={e=>patchSeat(i,{reveal:e.target.value as Reveal})}><option value="start">最初から表示</option><option value="showdown">ショーダウン時に表示</option><option value="never">最後まで非表示</option></select>
 {[0,1].map(j=><select key={j} aria-label={'カード'+(j+1)} value={s.cards?.[j]??''} onChange={e=>{const a=[s.cards?.[0]??'',s.cards?.[1]??''];a[j]=e.target.value;patchSeat(i,{cards:a.filter(Boolean)})}}><option value="">未入力</option>{deck.map(c=><option key={c} disabled={used.includes(c)&&s.cards?.[j]!==c} style={{color:colors[c[1]]}} value={c}>{c[0]+suits[c[1]]}</option>)}</select>)}</fieldset>)}
 <button onClick={()=>run(()=>setFrames([begin(config)]))}>アクション入力へ</button></>:f&&<>
 <div style={{background:'#174c40',color:'white',borderRadius:28,padding:16,textAlign:'center'}}>
 <div style={{display:'flex',flexWrap:'wrap',justifyContent:'center',gap:8}}>{f.round.players.map((p,i)=>i===config.hero?null:<div key={i} style={{opacity:p.folded?.4:1,border:i===f.round.next?'2px solid gold':'1px solid #8da99e',padding:5,borderRadius:8}}>Seat {i+1}{i===config.button?' D':''}<br/>{p.stack/config.bb} BB<br/>{[0,1].map(j=><Card key={j} card={(watch?publicSeat(p,ended):p).cards?.[j]}/>)}</div>)}</div>
 <p>{['PREFLOP','FLOP','TURN','RIVER'][f.street]} · POT {pot/config.bb} BB</p>
 <div>{f.board.map(c=><Card key={c} card={c}/>)}</div><p>{f.label}</p>
 <div>HERO · {f.round.players[config.hero].stack/config.bb} BB</div>
 {[0,1].map(j=><Card key={j} card={(watch?publicSeat(f.round.players[config.hero],ended):f.round.players[config.hero]).cards?.[j]}/>)}
 {f.note&&<div style={{background:'#203239',padding:10,marginTop:6,whiteSpace:'pre-wrap'}}>💭 {f.note}</div>}</div>
 {watch?<><input aria-label="再生位置" type="range" min={0} max={frames.length-1} value={index} onChange={e=>{setPlaying(false);setIndex(+e.target.value)}}/><button onClick={()=>{if(index===frames.length-1)setIndex(0);setPlaying(p=>!p)}}>{playing?'停止':'再生'}</button><select value={speed} onChange={e=>setSpeed(+e.target.value)}>{[.5,1,1.5,2,3].map(v=><option key={v}>{v}</option>)}</select><button onClick={()=>{setPlaying(false);setWatch(false)}}>編集に戻る</button></>:<>
 {actor&&<><p>Seat {f.round.next+1} のアクション · Call {Math.max(0,f.round.high-actor.paid)/config.bb} BB</p><input aria-label="レイズ先チップ額" type="number" value={amount} onChange={e=>setAmount(+e.target.value)}/><button onClick={()=>setAmount(f.round.high+f.round.minRaise)}>最小レイズ</button><button onClick={()=>setAmount(Math.max(f.round.high+f.round.minRaise,Math.round(pot/2)+f.round.high))}>50%目安</button>{f.round.next===config.hero&&<textarea placeholder="思考メモ（任意）" maxLength={500} value={note} onChange={e=>setNote(e.target.value)}/>}<div>{(['fold','check','call','raise','all-in'] as Action[]).map(a=><button key={a} onClick={()=>run(()=>{const next=move(f,a,amount,f.round.next===config.hero?note:'');setFrames(v=>[...v,next]);setNote('')})}>{a.toUpperCase()}</button>)}</div></>}
 {!actor&&!ended&&<><p>次のボードを選択</p>{Array.from({length:f.street===0?3:1},(_,i)=><select key={i} value={board[i]??''} onChange={e=>setBoard(b=>{const a=[...b];a[i]=e.target.value;return a})}><option value="">選択</option>{deck.filter(c=>!used.includes(c)&&!f.board.includes(c)).map(c=><option key={c} value={c}>{c[0]+suits[c[1]]}</option>)}</select>)}<button onClick={()=>run(()=>{const next=deal(config,f,board);setFrames(v=>[...v,next]);setBoard([])})}>配る</button></>}
 {ended&&<button onClick={()=>run(()=>{const r=finish(config,f);setResult('配分: '+r.awards.join(' / ')+' 未確定: '+r.unresolved)})}>結果計算</button>}
 <button disabled={frames.length<2} onClick={()=>{setFrames(v=>v.slice(0,-1));setResult('')}}>戻す</button><button onClick={()=>{setIndex(0);setWatch(true)}}>リプレイ</button></>}
 <button onClick={()=>{setPlaying(false);setFrames([]);setWatch(false);setResult('');setBoard([]);setNote('')}}>設定に戻る</button></>}
 {ended&&!watch&&<p>{result}</p>}<p role="status">{error}</p></section>
}
