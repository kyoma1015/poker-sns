import { test } from 'node:test'
import assert from 'node:assert/strict'
import { assertVideoCloudTestClient as guard } from '../../src/videoCloudTestGuard.ts'
const origin='https://poker-lzf8qc6g7-poker-sns.vercel.app'
const env={VITE_HAND_REPLAYER_ISOLATED:'true',VITE_SUPABASE_URL:'https://hbhyuotzginwysrineyo.supabase.co',PROD:true}
test('isolated replay preview starts',()=>{guard(env,origin);guard(env,'https://poker-sns-git-feature-hand-replayer-mvp-poker-sns.vercel.app')})
test('unsafe replay configuration fails closed',()=>{
 for(const patch of [{VITE_SUPABASE_URL:'https://wrong.supabase.co'},{PROD:false},{VITE_VIDEO_SERVER_ENABLED:'true'},{VITE_VIDEO_CLOUD_TEST_ENABLED:'true'},{VITE_VIDEO_CLOUD_TEST_ORIGIN:origin},{VITE_SERVICE_ROLE_KEY:'dummy'}]) assert.throws(()=>guard({...env,...patch},origin))
 for(const bad of [undefined,'http://poker-lzf8qc6g7-poker-sns.vercel.app','https://poker-sns-vert.vercel.app','https://evil.example']) assert.throws(()=>guard(env,bad))
})
test('legacy video fence remains enforced',()=>{
 const videoOrigin='https://poker-id-video-test-example.vercel.app'
 const video={VITE_SUPABASE_URL:env.VITE_SUPABASE_URL,PROD:true,VITE_VIDEO_CLOUD_TEST_ENABLED:'true',VITE_VIDEO_CLOUD_TEST_ORIGIN:videoOrigin}
 guard(video,videoOrigin)
 assert.throws(()=>guard(video,origin))
 assert.throws(()=>guard({VITE_SUPABASE_URL:env.VITE_SUPABASE_URL,PROD:true},origin))
 guard({VITE_SUPABASE_URL:'https://ordinary.supabase.co',PROD:true},'https://poker-sns-vert.vercel.app')
})

import {readFileSync} from 'node:fs'
test('editor and public playback wait for collection and use shared pot projection',()=>{
 for(const file of ['HandReplayer.tsx','PublicReplay.tsx']){
  const source=readFileSync(new URL('../../src/hand-replayer/'+file,import.meta.url),'utf8')
  assert.match(source,/const collecting=useCollection/)
  assert.match(source,/if\(!playing[^\n]*\|\|collecting(?:\|\|paying)?\)return/)
  assert.match(source,/<ReplayTableView[^\n]*collecting,paying,settled/)
  assert.match(source,/collectionPending\(/)
 }
 const editor=readFileSync(new URL('../../src/hand-replayer/HandReplayer.tsx',import.meta.url),'utf8')
 assert.match(editor,/!actor&&!ended&&!collecting/)
 assert.match(editor,/const run=\(fn:\(\)=>void\)=>\{if\(collecting\|\|paying\)return/)
 assert.match(editor,/disabled=\{busy\|\|paying\|\|collecting\}/)
 const css=readFileSync(new URL('../../src/hand-replayer/replayer.css',import.meta.url),'utf8')
 assert.match(css,/hr-collect-chip \.55s \.3s/)
})

import ts from 'typescript'
import vm from 'node:vm'
test('collection hook delays pot credit and playback, cancels stale timers and skips empty rounds',()=>{
 const source=readFileSync(new URL('../../src/hand-replayer/ReplayEffects.tsx',import.meta.url),'utf8')
 const js=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.CommonJS,jsx:ts.JsxEmit.ReactJSX,target:ts.ScriptTarget.ES2022}}).outputText
 let state, deps, cleanup, now=0, seq=0
 const timers=new Map()
 const react={useState:()=>[state,v=>{state=v}],useEffect:(fn,next)=>{if(!deps||next.some((v,i)=>v!==deps[i])){cleanup?.();deps=next;cleanup=fn()}}}
 const presentationSource=readFileSync(new URL('../../src/hand-replayer/replayPresentation.ts',import.meta.url),'utf8')
 const presentationJs=ts.transpileModule(presentationSource,{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText
 const presentation={}
 vm.runInNewContext(presentationJs,{exports:presentation})
 const exports={}
 vm.runInNewContext(js,{exports,require:name=>{if(name==='react')return react;if(name==='react/jsx-runtime')return {};if(name==='./replayPresentation')return presentation;throw Error(name)},setTimeout:(fn,ms)=>{timers.set(++seq,{fn,at:now+ms});return seq},clearTimeout:id=>timers.delete(id)})
 const advance=ms=>{now+=ms;for(const [id,t] of timers){if(t.at<=now){timers.delete(id);t.fn()}}}
 const {useCollection:simulateCollection,collectionPending,visiblePot,COLLECTION_MS}=exports
 const players=[{paid:10,committed:30},{paid:10,committed:30},{paid:0,committed:5}]
 const frame={}, nextFrame={}
 const render=(f,next)=>{const locked=simulateCollection(f,collectionPending(players,next));return {locked,pot:visiblePot(players,next,locked),canAdvance:!locked}}
 assert.equal(COLLECTION_MS,850)
 assert.deepEqual(render(frame,1),{locked:false,pot:45,canAdvance:true})
 assert.deepEqual(render(frame,-1),{locked:true,pot:45,canAdvance:false})
 advance(849)
 assert.deepEqual(render(frame,-1),{locked:true,pot:45,canAdvance:false})
 advance(1)
 assert.deepEqual(render(frame,-1),{locked:false,pot:65,canAdvance:true})
 assert.equal(timers.size,0)
 assert.equal(render(nextFrame,-1).locked,true)
 advance(400)
 const third={}
 assert.equal(render(third,-1).locked,true)
 advance(450)
 assert.equal(render(third,-1).locked,true)
 advance(400)
 assert.equal(render(third,-1).locked,false)
 // Revisit the same completed frame after returning to an open round.
 assert.equal(render(frame,1).locked,false)
 advance(0)
 assert.deepEqual(render(third,-1),{locked:true,pot:45,canAdvance:false})
 advance(849)
 assert.equal(render(third,-1).locked,true)
 advance(1)
 assert.deepEqual(render(third,-1),{locked:false,pot:65,canAdvance:true})
 assert.equal(timers.size,0)
 assert.equal(collectionPending([{paid:0}],-1),false)
 assert.equal(collectionPending(players,0),false)
})

test('editor payout waits for collection and locks playback until awards settle',()=>{
 const editor=readFileSync(new URL('../../src/hand-replayer/HandReplayer.tsx',import.meta.url),'utf8')
 assert.match(editor,/const paying=useCollection\(f,!!result&&result.unresolved===0\)/)
 assert.match(editor,/const settled=result\?\.unresolved===0&&!paying/)
 const renderer=readFileSync(new URL('../../src/hand-replayer/replayTable.ts',import.meta.url),'utf8')
 assert.match(renderer,/result\?0:visiblePot\(/)
 assert.match(renderer,/m\.paying&&/)
 assert.match(editor,/<ReplayTableView[^\n]*collecting,paying,settled/)
 assert.match(editor,/disabled=\{paying\|\|collecting/)
})

test('all three playback paths use the shared renderer and preserve privacy',()=>{
 const read=name=>readFileSync(new URL('../../src/hand-replayer/'+name,import.meta.url),'utf8')
 for(const name of ['HandReplayer.tsx','PublicReplay.tsx'])assert.match(read(name),/<ReplayTableView/)
 assert.match(read('ReplayTableView.tsx'),/drawReplayTable\(ctx,model,progress\)/)
 assert.match(read('exportVideo.ts'),/drawReplayTable\(ctx,/)
 assert.match(read('exportVideo.ts'),/publicSeat\(p,ended\),paid:p\.paid/)
 assert.doesNotMatch(read('exportVideo.ts'),/ctx\.ellipse\(/)
})

test('editor exposes no ante, touchable card hints and descriptive home choices without redundant publish text',()=>{
 const source=readFileSync(new URL('../../src/hand-replayer/HandReplayer.tsx',import.meta.url),'utf8')
 assert.match(source,/アンティなし（リング）/)
 assert.match(source,/mode==='none'\?\{\.\.\.c,ante:0\}/)
 assert.match(source,/下のカードをタップして選択・変更/)
 assert.match(source,/className="hr-home-copy"/)
 assert.match(source,/setPublishOpen\(true\)/)
 assert.match(source,/publishSavedHand\(supabase,d\.id,publishText,publishNotes\)/)
 assert.doesNotMatch(source,/aria-label="投稿本文"/)
 assert.match(source,/checked=\{publishNotes\}/)
 const table=readFileSync(new URL('../../src/hand-replayer/replayTable.ts',import.meta.url),'utf8')
 assert.match(table,/layer<3/)
 assert.match(table,/i<8/)
 assert.match(table,/drawReplaySuit\(ctx,c\[1\]/)
 assert.match(source,/setupSeatOrder\(config\.seats\.length,config\.button,config\.hero\)/)
 assert.doesNotMatch(source,/<label> BTN <select/)
})

test('both replay composers require explicit submission and use the owner-only publication RPC',()=>{
 const read=name=>readFileSync(new URL('../../src/'+name,import.meta.url),'utf8')
 const editor=read('hand-replayer/HandReplayer.tsx'),timeline=read('Timeline.tsx'),store=read('hand-replayer/persistence.ts')
 assert.match(editor,/aria-label="ハンドヒストリーを投稿"/)
 assert.match(timeline,/ハンドヒストリーを添付/)
 assert.match(timeline,/hands\.filter\(h=>isFinishedHand\(h\.payload\)\)/)
 assert.match(timeline,/publishSavedHand\(supabase,selectedHand\.id,content,replayNotes\)/)
 assert.match(store,/p_draft_id:id,p_content:content\.trim\(\),p_publish_notes:publishNotes/)
 assert.match(timeline,/if\(selectedHand\)\{setMessage\('ハンドヒストリーを解除/)
})
