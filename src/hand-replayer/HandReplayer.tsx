import {useEffect,useState,useRef} from 'react'
import './replayer.css'
import {exportVideo} from './exportVideo'
import {ReplayCard,SeatEffect,actionEffect,TableChips,useCollection,collectionPending,visiblePot} from './ReplayEffects'
import {positionName} from './positions'
import {supabase} from '../supabase'
import {draftStore} from './persistence'
import type {SavedHand} from './persistence'
const store=draftStore(supabase)
import {begin,move,deal,finish,closeStreet,confirmStartingStack} from './hand'
import type {Frame,HandConfig} from './hand'
import type {Action} from './betting'
import type {Reveal} from './core'
import {replayDelay,publicSeat,sidePots} from './core'
const deck=[...'shdc'].flatMap(s=>[...'AKQJT98765432'].map(r=>r+s))
const suits:Record<string,string>={s:'♠',h:'♥',d:'♦',c:'♣'}
const colors:Record<string,string>={s:'#222936',h:'#dc354c',d:'#2675d9',c:'#15955c'}
const Card=ReplayCard
function CardPicker({value,used,onChange,label}:{value?:string;used:string[];onChange:(card:string)=>void;label:string}){const [open,setOpen]=useState(false);return <div className="hr-picker"><button className="hr-card-trigger" type="button" aria-label={label} aria-expanded={open} onClick={()=>setOpen(v=>!v)}><Card card={value}/></button>{open&&<div className="hr-deck" role="group" aria-label={label}>{[...'shdc'].map(s=><div className="hr-suit" key={s}>{deck.filter(c=>c[1]===s).map(c=><button type="button" key={c} disabled={used.includes(c)&&c!==value} aria-label={c} onClick={()=>{onChange(c);setOpen(false)}} style={{color:colors[c[1]],background:'#f6f7fa',minHeight:36,border:'1px solid #444',borderRadius:5,fontWeight:700}}>{c[0]+suits[c[1]]}</button>)}</div>)}<button type="button" onClick={()=>{onChange('');setOpen(false)}}>解除</button></div>}</div>}
function UnitInput({value,bb,unit,onChange,label,disabled=false}:{value:number;bb:number;unit:'bb'|'chips';onChange:(n:number)=>void;label:string;disabled?:boolean}){const scale=unit==='bb'?Math.max(1,bb):1;const [editing,setEditing]=useState<string|null>(null);useEffect(()=>setEditing(null),[unit,scale]);return <span className="hr-unit-input"><input aria-label={label} type="text" inputMode={unit==='bb'?'decimal':'numeric'} disabled={disabled} value={editing??String(Number((value/scale).toFixed(6)))} onBlur={()=>setEditing(null)} onChange={e=>{const raw=e.target.value;if(!/^\d*(\.\d*)?$/.test(raw))return;setEditing(raw);const n=Math.round(Number(raw)*scale);if(raw!==''&&raw!=='.'&&Number.isSafeInteger(n)&&n>=0)onChange(n)}}/><span>{unit==='bb'?'BB':'点'}</span></span>}
const initial=(n=6):HandConfig=>({seats:Array.from({length:n},(_,i)=>({stack:0,unknownStack:true,committed:0,folded:false,reveal:i===0?'start':'never'})),button:0,hero:0,sb:500,bb:1000,ante:1000,anteMode:'bb'})
export default function HandReplayer(){
 const [config,setConfig]=useState<HandConfig>(()=>initial())
 const [frames,setFrames]=useState<Frame[]>([])
 const [index,setIndex]=useState(0),[watch,setWatch]=useState(false),[playing,setPlaying]=useState(false)
 const [note,setNote]=useState(''),[amount,setAmount]=useState(2500),[board,setBoard]=useState<string[]>([]),[error,setError]=useState('')
 const [speed,setSpeed]=useState(1)
 const [choices,setChoices]=useState<Record<number,number[]>>({})
 useEffect(()=>setChoices({}),[frames])
 const [saved,setSaved]=useState<SavedHand[]>([])
 const [draftId,setDraftId]=useState<string>()
 const [title,setTitle]=useState('ハンド履歴')
 const [busy,setBusy]=useState(false)
 const [exporting,setExporting]=useState(false)
 const exportController=useRef<AbortController|null>(null)
 useEffect(()=>()=>exportController.current?.abort(),[])
 const [shareStatus,setShareStatus]=useState('')
 const [publishNotes,setPublishNotes]=useState(true)
 const [publishText,setPublishText]=useState(''),[publishedId,setPublishedId]=useState<string>()
 const [historyOwner,setHistoryOwner]=useState<string>()
 const [authState,setAuthState]=useState<'checking'|'guest'|'signed-in'>('checking')
 const isolated=import.meta.env.VITE_HAND_REPLAYER_ISOLATED==='true' && import.meta.env.VITE_SUPABASE_URL==='https://hbhyuotzginwysrineyo.supabase.co'
 const preview=typeof location!=='undefined' && /^https:\/\/poker-[a-z0-9-]+-poker-sns\.vercel\.app$/.test(location.origin)
 const cloudAllowed=(!preview||isolated)&&authState==='signed-in'
 const publishing=useRef(false)
 const generation=useRef(0)
 useEffect(()=>{
 let previous:string|undefined
 const {data:{subscription}}=supabase.auth.onAuthStateChange((_event,session)=>{
 const current=session?.user.id
 setAuthState(current?'signed-in':'guest')
 if(previous!==current){generation.current++;exportController.current?.abort();setHistoryOwner(current);setBusy(false);setSaved([]);setPublishedId(undefined);setShareStatus('');setPublishText('');setPublishNotes(false);setDraftId(undefined);setFrames([]);setConfig(initial());setTitle('ハンド履歴');setPlaying(false);setWatch(false);setNote('');setBoard([]);setError('')}
 previous=current
 })
 return ()=>{generation.current++;subscription.unsubscribe()}
 },[])
 const asyncRun=async(fn:(valid:()=>boolean)=>Promise<void>)=>{if(!cloudAllowed){setError('保存・投稿にはログインと正しい接続先が必要です。');return}const g=generation.current;const valid=()=>g===generation.current;setBusy(true);try{await fn(valid);if(valid())setError('')}catch(e){if(valid())setError(e instanceof Error?e.message:String(e))}finally{if(valid())setBusy(false)}}
 useEffect(()=>{if(!cloudAllowed||!historyOwner)return;let active=true;const g=generation.current;void store.list().then(rows=>{if(active&&g===generation.current)setSaved(existing=>{const ids=new Set(existing.map(d=>d.id));return [...existing,...rows.filter(d=>!ids.has(d.id))]})}).catch(e=>{if(active&&g===generation.current)setError(e instanceof Error?e.message:String(e))});return()=>{active=false}},[cloudAllowed,historyOwner])
 const load=(d:SavedHand)=>{setPublishedId(undefined);setShareStatus('');setPublishText('');setPublishNotes(false);setPlaying(false);setWatch(false);setIndex(0);setConfig(d.payload.config);setFrames(d.payload.frames);setDraftId(d.id);setTitle(d.title);setBoard([]);setNote('')}

 const [unit,setUnit]=useState<'bb'|'chips'>('bb')
 const [raiseOpen,setRaiseOpen]=useState(false)
 
 const fmt=(n:number)=>unit==='bb'?Number((n/Math.max(1,config.bb)).toFixed(2))+' BB':n.toLocaleString()+' 点'
 const f=frames[watch?index:frames.length-1]
 const collecting=useCollection(f,!!f&&collectionPending(f.round.players,f.round.next))
 const ended=!!f&&f.round.next<0&&(f.street===3||f.round.players.filter(p=>!p.folded).length===1)
 const result=ended&&f&&!collecting?finish(config,f):null
 const paying=useCollection(f,!!result&&result.unresolved===0)
 const settled=result?.unresolved===0&&!paying
 const run=(fn:()=>void)=>{if(collecting||paying)return;try{fn();setError('')}catch(e){setError(e instanceof Error?e.message:String(e))}}
 useEffect(()=>{if(!playing||!watch||!f||collecting||paying)return;if(index>=frames.length-1){setPlaying(false);return}const t=setTimeout(()=>setIndex(i=>i+1),replayDelay(f.note,speed,6,f.label));return()=>clearTimeout(t)},[playing,watch,index,frames,f,speed,collecting,paying])
 const patchSeat=(i:number,patch:Partial<HandConfig['seats'][number]>)=>setConfig(c=>({...c,seats:c.seats.map((s,j)=>i===j?{...s,...patch}:s)}))
 const pot=f?visiblePot(f.round.players,f.round.next,collecting):0
 const previous=frames[(watch?index:frames.length-1)-1]
 const effect=f&&actionEffect(previous&&{...previous,next:previous.round.next,players:previous.round.players},{...f,next:f.round.next,players:f.round.players})
 const [entryStack,setEntryStack]=useState('')
 const [pendingAction,setPendingAction]=useState<Action|null>(null)
 useEffect(()=>{setPendingAction(null);setEntryStack('')},[frames])
 const actor=f&&f.round.next>=0?f.round.players[f.round.next]:undefined
 const used=config.seats.flatMap(s=>s.cards??[])
 return <section className="hr-editor" style={{maxWidth:620,margin:'auto',padding:12,paddingBottom:'calc(110px + env(safe-area-inset-bottom, 0px))',minWidth:0}}>
 <h2>Hand Replayer</h2>{preview&&<p role="status">{isolated?'隔離検証DB（設定確認済み）':'接続先未確認：保存・投稿停止'}</p>}<p>{authState==='checking'?'ログイン確認中':authState==='guest'?'未ログイン：作成・再生は利用可能。保存・タイムライン投稿にはログインが必要です。':'ログイン済み'}</p>{authState==='guest'&&<a href="/login" onClick={e=>{if(frames.length&&!window.confirm('未保存のハンドは失われます。ログインへ進みますか？'))e.preventDefault()}}>ログイン画面へ</a>}<div className="hr-guide"><strong>表示・入力単位</strong><div><button aria-pressed={unit==='bb'} onClick={()=>setUnit('bb')}>BB表記</button><button aria-pressed={unit==='chips'} onClick={()=>setUnit('chips')}>点表記</button></div><small>すべての金額に反映されます。</small></div>
 <details><summary>ハンド履歴</summary><button disabled={!cloudAllowed||busy} onClick={()=>void asyncRun(async valid=>{const rows=await store.list();if(valid())setSaved(rows)})}>一覧を取得</button>
 {saved.map(d=><div key={d.id}><button disabled={busy||collecting||paying} onClick={()=>load(d)}>{d.title} · 編集</button><button disabled={busy||collecting||paying} onClick={()=>{load(d);setWatch(true);setPlaying(true)}}>再生</button><button disabled={busy||collecting||paying} onClick={()=>{if(window.confirm('このハンドを削除しますか？'))void asyncRun(async valid=>{await store.remove(d.id);if(!valid())return;setSaved(s=>s.filter(x=>x.id!==d.id));if(draftId===d.id)setDraftId(undefined)})}}>削除</button></div>)}
 </details>
 <label>タイトル <input maxLength={120} value={title} onChange={e=>setTitle(e.target.value)}/></label>
 <button disabled={!cloudAllowed||busy||paying||collecting||!frames.length} onClick={()=>void asyncRun(async valid=>{const d=await store.save(title,{version:1,config,frames},draftId);if(!valid())return;setDraftId(d.id);setSaved(s=>[d,...s.filter(x=>x.id!==d.id)])})}>保存</button>
 <details><summary>タイムラインにハンドを投稿</summary>
 <p>公開設定に従ってカードを表示します。思考メモは初期設定では非公開です。</p>
 <label><input type="checkbox" checked={publishNotes} onChange={e=>setPublishNotes(e.target.checked)}/>思考メモを公開する</label><textarea aria-label="投稿本文" maxLength={1000} value={publishText} onChange={e=>setPublishText(e.target.value)}/>
 <button disabled={!cloudAllowed||busy||paying||collecting||!ended||!!publishedId} onClick={()=>{if(publishing.current)return;if(!window.confirm(publishNotes?'思考メモを含めてタイムラインに投稿しますか？':'思考メモを含めずタイムラインに投稿しますか？'))return;publishing.current=true;void asyncRun(async valid=>{try{const d=await store.save(title,{version:1,config,frames},draftId);if(!valid())return;setDraftId(d.id);setSaved(s=>[d,...s.filter(x=>x.id!==d.id)]);const {data,error}=await supabase.rpc('hand_replayer_publish',{p_draft_id:d.id,p_content:publishText,p_publish_notes:publishNotes});if(error)throw error;if(valid()&&typeof data==='string')setPublishedId(data)}finally{publishing.current=false}})}}>タイムラインに投稿</button>
 {publishedId&&<a href={'/post/'+encodeURIComponent(publishedId)}>投稿を開く</a>}
 </details>
 <button disabled={busy||paying||collecting} onClick={()=>{setPublishedId(undefined);setShareStatus('');setPublishText('');setPublishNotes(false);setDraftId(undefined);setTitle('ハンド履歴');setFrames([]);setConfig(initial());setWatch(false);setPlaying(false);setBoard([]);setNote('')}}>新規作成</button>
 {!frames.length?<><label>人数 <select value={config.seats.length} onChange={e=>setConfig(initial(+e.target.value))}>{Array.from({length:8},(_,i)=><option key={i}>{i+2}</option>)}</select></label>
 <label> Hero <select value={config.hero} onChange={e=>setConfig(c=>({...c,hero:+e.target.value}))}>{config.seats.map((_,i)=><option key={i} value={i}>{positionName(config.seats.length,config.button,i)}</option>)}</select></label>
 <label> BTN <select value={config.button} onChange={e=>setConfig(c=>({...c,button:+e.target.value}))}>{config.seats.map((_,i)=><option key={i} value={i}>{positionName(config.seats.length,config.button,i)}</option>)}</select></label>
 <div className="hr-guide"><strong>① ブラインドとアンティ</strong><p>1BBの基準となる点数を設定してください。</p><label className="hr-field">1BBの基準（点）<UnitInput label="BB基準点" value={config.bb} bb={config.bb} unit="chips" onChange={n=>{if(n>0)setConfig(c=>({...c,bb:n}))}}/></label>{(['sb','ante'] as const).map(k=><label key={k} className="hr-field">{k==='sb'?'SB':'アンティ'}<UnitInput label={k} value={config[k]} bb={config.bb} unit={unit} onChange={n=>setConfig(c=>({...c,[k]:n}))}/></label>)}</div>
 <label>アンティ <select value={config.anteMode} onChange={e=>setConfig(c=>({...c,anteMode:e.target.value as 'bb'|'each'}))}><option value="bb">BBアンティ</option><option value="each">全員</option></select></label>
 <div className="hr-guide"><strong>② スタックとハンドの入力</strong><p>HEROの開始スタックは必須です。他の席は参加時に入力できます。フォールドする席は空欄で構いません。</p></div>
 {config.seats.map((s,i)=><fieldset key={i} className={i===config.hero?'hr-hero':''}><legend>{positionName(config.seats.length,config.button,i)}{i===config.hero?' · HERO（あなた）':''}</legend><label className="hr-field">名前（任意）<input maxLength={24} placeholder={i===config.hero?'HERO':'名前'} value={s.name??''} onChange={e=>patchSeat(i,{name:e.target.value})}/></label><label className="hr-field">開始スタック<input aria-label="開始スタック" inputMode="decimal" placeholder={i===config.hero?'必須':'任意'} value={s.unknownStack?'':String(s.stack/(unit==='bb'?config.bb:1))} onChange={e=>{const v=e.target.value,n=Math.round(Number(v)*(unit==='bb'?config.bb:1));if(v==='')patchSeat(i,{stack:0,unknownStack:true});else if(Number.isSafeInteger(n)&&n>0)patchSeat(i,{stack:n,unknownStack:false})}}/>{unit==='bb'?'BB':'点'}</label><label className="hr-field">ハンド表示<select aria-label="公開設定" value={s.reveal} onChange={e=>patchSeat(i,{reveal:e.target.value as Reveal})}><option value="start">最初から表示</option><option value="showdown">ショーダウン時に表示</option><option value="never">最後まで非表示</option></select></label>
 <div className="hr-field">ハンド</div><div className="hr-card-row">{[0,1].map(j=><CardPicker key={j} label={'カード'+(j+1)} value={s.cards?.[j]} used={used} onChange={card=>{const a=[s.cards?.[0]??'',s.cards?.[1]??''];a[j]=card;patchSeat(i,{cards:a.filter(Boolean)})}}/>)}</div></fieldset>)}
 <button disabled={config.seats[config.hero].unknownStack} onClick={()=>run(()=>setFrames([begin(config)]))}>アクション入力へ</button></>:f&&<>
 <div className="hr-table-shell" style={{color:'white',borderRadius:18,padding:8,textAlign:'center'}}>
 <div style={{position:'relative',height:460,maxWidth:420,margin:'auto'}}>
 <div className="hr-felt" style={{position:'absolute',inset:'42px 28px 42px',borderRadius:'48%'}}/>
 {f.round.players.map((p,i)=>{
 const angle=(i-config.hero)*2*Math.PI/config.seats.length
 const hero=i===config.hero
 return <div key={i} style={{position:'absolute',left:(50-39*Math.sin(angle))+'%',top:(50+39*Math.cos(angle))+'%',transform:'translate(-50%,-50%)',opacity:p.folded?.35:1,transition:'opacity .25s',minWidth:62,zIndex:2}}>
 <div style={{background:'#24343b',border:hero?'2px solid #38bdf8':i===f.round.next?'2px solid #e2c38a':'1px solid #78918b',boxShadow:i===f.round.next?'0 0 0 2px #facc15, 0 0 14px #facc1599':undefined,borderRadius:8,padding:4,fontSize:11}}>{positionName(config.seats.length,config.button,i)+(p.name?' · '+p.name:hero?' · HERO':'')}<br/>{p.unknownStack?'? BB':fmt(p.stack+(settled?(result?.awards[i]??0)+p.committed-closeStreet(f.round).players[i].committed:0))}</div>
 {!p.folded&&<div className="hr-card-pair">{[0,1].map(j=><Card key={j} card={(watch?publicSeat(p,ended):p).cards?.[j]}/>)}</div>}
 {settled&&result&&<span className={'hr-net '+(result.awards[i]-closeStreet(f.round).players[i].committed>=0?'hr-positive':'hr-negative')}>{result.awards[i]-closeStreet(f.round).players[i].committed>0?'+':''}{Number(((result.awards[i]-closeStreet(f.round).players[i].committed)/config.bb).toFixed(2))} BB{result.awards[i]>0&&<b> WIN {fmt(result.awards[i])}</b>}</span>}{effect?.seat===i&&!result&&<SeatEffect key={watch?index:frames.length-1} label={effect.label} paid={effect.paid} angle={angle} fmt={fmt}/>}<TableChips key={(watch?index:frames.length-1)+':'+i} paid={f.round.next<0&&!collecting?0:p.paid} angle={angle} collect={collecting} animate={effect?.seat===i} fmt={fmt}/></div>
 })}
 <div style={{position:'absolute',top:'39%',left:0,right:0}}><small>{['PREFLOP','FLOP','TURN','RIVER'][f.street]}</small><div style={{fontWeight:800}}>POT {fmt(settled?0:pot)}</div><div key={f.board.join(',')} style={{display:'flex',justifyContent:'center',gap:2}}>{f.board.map(c=><Card key={c} card={c}/>)}</div><p style={{color:'#e2c38a'}}>{effect?positionName(config.seats.length,config.button,effect.seat)+' '+effect.label:f.label}</p></div>
 {paying&&result?.awards.map((award,i)=>{const angle=(i-config.hero)*2*Math.PI/config.seats.length;return award>0?<div key={i} className="hr-award" style={{'--award-x':(-Math.sin(angle)*130)+'px','--award-y':(Math.cos(angle)*175)+'px'} as import('react').CSSProperties}><svg aria-hidden="true" width="25" height="25" viewBox="0 0 32 32"><ellipse cx="16" cy="18" rx="14" ry="13" fill="#74252e"/><circle cx="16" cy="15" r="14" fill="#c43b49" stroke="#f8e9df"/><circle cx="16" cy="15" r="11.5" fill="none" stroke="#fff4e5" strokeWidth="4" strokeDasharray="6 6"/><circle cx="16" cy="15" r="8" fill="none" stroke="#f8e9df"/></svg>{fmt(award)}</div>:null})}
 </div>
 {f.note&&<div style={{background:'#203239',padding:10,marginTop:8,whiteSpace:'pre-wrap',textAlign:'left'}}>💭 {f.note}</div>}</div>
 {collecting&&<p role="status">チップ回収中…</p>}{watch?<><input disabled={paying||collecting} aria-label="再生位置" type="range" min={0} max={frames.length-1} value={index} onChange={e=>{setPlaying(false);setIndex(+e.target.value)}}/><button disabled={paying||collecting} onClick={()=>{if(index===frames.length-1)setIndex(0);setPlaying(p=>!p)}}>{playing?'停止':'再生'}</button><select value={speed} onChange={e=>setSpeed(+e.target.value)}>{[.5,1,1.5,2,3].map(v=><option key={v}>{v}</option>)}</select><button disabled={paying||collecting} onClick={()=>{setPlaying(false);setWatch(false)}}>編集に戻る</button></>:<>
 {actor?.unknownStack&&f&&pendingAction&&<div className="hr-guide"><strong>参加する場合は開始スタックを入力</strong><p>ブラインド・アンティ支払い前の金額（{unit==='bb'?'BB':'点'}）</p><input inputMode="decimal" value={entryStack} onChange={e=>setEntryStack(e.target.value)}/><button onClick={()=>run(()=>{const n=Math.round(Number(entryStack)*(unit==='bb'?config.bb:1));const confirmed=confirmStartingStack(config,frames,n);setConfig(confirmed.config);const current=confirmed.frames[confirmed.frames.length-1];const action=pendingAction;setEntryStack('');setPendingAction(null);setRaiseOpen(false);if(current.round.next!==f.round.next){setFrames(confirmed.frames);return}if(action==='raise'){const p=current.round.players[current.round.next];setAmount(Math.min(p.paid+p.stack,current.round.high+current.round.minRaise));setFrames(confirmed.frames);setRaiseOpen(true);return}if(action){try{const next=move(current,action,amount,f.round.next===config.hero?note:'');setFrames([...confirmed.frames,next]);setNote('');return}catch{/* Confirm stack but allow a different legal action. */}}setFrames(confirmed.frames)})}>スタック確定</button></div>}{actor&&<><div className={'hr-guide '+(f.round.next===config.hero?'hr-hero':'')}><strong>{positionName(config.seats.length,config.button,f.round.next)+(f.round.next===config.hero?' · HERO（あなた）':'')} の番です</strong><p>コールに必要な額：{fmt(Math.max(0,f.round.high-actor.paid))}</p><p>次のアクションを選択してください。</p><button aria-expanded={raiseOpen} onClick={()=>{if(actor.unknownStack){setPendingAction('raise');return}setAmount(Math.min(actor.paid+actor.stack,f.round.high+f.round.minRaise));setRaiseOpen(v=>!v)}}>{f.round.high===0?'BET（金額入力）':'RAISE（金額入力）'}</button>{raiseOpen&&<div><label className="hr-field">{f.round.high===0?'ベット額':'このストリートで出す合計額（レイズ先）'}<UnitInput label="レイズ先チップ額" value={amount} bb={config.bb} unit={unit} onChange={setAmount}/></label><button className="hr-confirm" disabled={(()=>{try{move(f,'raise',amount);return false}catch{return true}})()} onClick={()=>run(()=>{const next=move(f,'raise',amount,f.round.next===config.hero?note:'');setFrames(v=>[...v,next]);setRaiseOpen(false);setNote('')})}>確定：{fmt(amount)}{f.round.high===0?' BET':' RAISE'}</button></div>}{f.round.next===config.hero&&<textarea placeholder="思考メモ（任意）" maxLength={500} value={note} onChange={e=>setNote(e.target.value)}/>}<div>{(['fold','check','call','all-in'] as Action[]).map(a=><button key={a} disabled={(()=>{try{if(actor.unknownStack&&a!=='fold')return false;move(f,a,amount);return false}catch{return true}})()} onClick={()=>run(()=>{if(actor.unknownStack&&a!=='fold'){setPendingAction(a);return}const next=move(f,a,amount,f.round.next===config.hero?note:'');setFrames(v=>[...v,next]);setRaiseOpen(false);setNote('')})}>{a.toUpperCase()}</button>)}</div></div></>}
 {!actor&&!ended&&!collecting&&<><p>次のステップ：{f.street===0?'フロップ3枚':f.street===1?'ターン1枚':'リバー1枚'}を選択してください。</p><div className="hr-card-row">{Array.from({length:f.street===0?3:1},(_,i)=><CardPicker key={i} label={'ボードカード'+(i+1)} value={board[i]} used={[...used,...f.board,...board.filter((_,j)=>j!==i)]} onChange={card=>setBoard(b=>{const a=[...b];a[i]=card;return a})}/>)}</div><button disabled={Array.from({length:f.street===0?3:1},(_,i)=>board[i]).some(c=>!c)} onClick={()=>run(()=>{const next=deal(config,f,board);setFrames(v=>[...v,next]);setBoard([])})}>ボードに反映する</button></>}

 <button disabled={paying||collecting||frames.length<2} onClick={()=>{setRaiseOpen(false);setFrames(v=>v.slice(0,-1))}}>戻す</button><button disabled={paying||collecting} onClick={()=>{setIndex(0);setWatch(true)}}>リプレイ</button></>}
 <button disabled={paying||collecting} onClick={()=>{setPlaying(false);setFrames([]);setWatch(false);setBoard([]);setNote('')}}>設定に戻る</button></>}
 {result&&result.unresolved>0&&!watch&&f&&<div className="hr-guide"><strong>勝者を選択（複数選択でチョップ）</strong>{sidePots(closeStreet(f.round).players).map((pot,k)=>pot.eligible.length>1&&(f.board.length!==5||pot.eligible.some(i=>f.round.players[i].cards?.length!==2))?<fieldset key={k}><legend>{k===0?'メインポット':'サイドポット '+k} · {fmt(pot.amount)}</legend>{pot.eligible.map(i=><button key={i} aria-pressed={choices[k]?.includes(i)??false} onClick={()=>{const old=choices[k]??[];const selected=old.includes(i)?old.filter(j=>j!==i):[...old,i];setChoices(v=>({...v,[k]:selected}))}}>{positionName(config.seats.length,config.button,i)}</button>)}</fieldset>:null)}<button disabled={finish(config,{...f,winners:choices}).unresolved>0} onClick={()=>setFrames(v=>v.map((x,j)=>j===v.length-1?{...x,winners:choices}:x))}>勝敗を確定</button></div>}{result&&!paying&&<div className="hr-guide"><strong>ハンド終了</strong><p>{result.unresolved>0?'未確定ポット: '+fmt(result.unresolved):'配分: '+result.awards.map(fmt).join(' / ')}</p><button disabled={busy||!cloudAllowed} onClick={()=>void asyncRun(async valid=>{const d=await store.save(title,{version:1,config,frames},draftId);if(valid()){setDraftId(d.id);setSaved(v=>[d,...v.filter(x=>x.id!==d.id)])}})}>ハンドを保存</button><button disabled={!cloudAllowed||busy||paying||collecting||!ended||!!publishedId} onClick={()=>{if(publishing.current)return;if(!window.confirm(publishNotes?'思考メモを含めてタイムラインに投稿しますか？':'思考メモを含めずタイムラインに投稿しますか？'))return;publishing.current=true;void asyncRun(async valid=>{try{const d=await store.save(title,{version:1,config,frames},draftId);if(!valid())return;setDraftId(d.id);setSaved(s=>[d,...s.filter(x=>x.id!==d.id)]);const {data,error}=await supabase.rpc('hand_replayer_publish',{p_draft_id:d.id,p_content:publishText,p_publish_notes:publishNotes});if(error)throw error;if(valid()&&typeof data==='string')setPublishedId(data)}finally{publishing.current=false}})}}>タイムラインに投稿</button><button disabled={exporting||busy} onClick={async()=>{const g=generation.current;const controller=new AbortController();exportController.current=controller;setExporting(true);try{const blob=await exportVideo(config,frames,publishNotes,controller.signal);if(g!==generation.current)return;const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='hand-replayer.mp4';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000)}catch(e){if(g===generation.current&&!controller.signal.aborted)setError(e instanceof Error?e.message:String(e))}finally{if(exportController.current===controller){exportController.current=null;setExporting(false)}}}}>{exporting?'動画生成中…':'MP4動画を保存'}</button>{exporting&&<button onClick={()=>exportController.current?.abort()}>動画生成をキャンセル</button>}<button onClick={()=>{setIndex(0);setWatch(true);setPlaying(true)}}>もう一度再生</button><button onClick={()=>{setPlaying(false);setWatch(false)}}>編集</button>{publishedId&&<><button onClick={async()=>{const url=new URL('/post/'+encodeURIComponent(publishedId),window.location.origin).href;try{if(navigator.share){await navigator.share({title:'Hand Replayer',url});return}await navigator.clipboard.writeText(url);setShareStatus('リンクをコピーしました')}catch(e){if(!(e instanceof DOMException&&e.name==='AbortError'))setShareStatus('共有できませんでした。投稿リンクをご利用ください。')}}}>リンクを共有</button><span role="status">{shareStatus}</span></>}{publishedId&&<a href={'https://twitter.com/intent/tweet?url='+encodeURIComponent(new URL('/post/'+encodeURIComponent(publishedId),window.location.origin).href)} target="_blank" rel="noopener noreferrer">Xにシェア</a>}</div>}<p role="status">{error}</p></section>
}
