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
  assert.match(source,/if\(!playing[^\n]*\|\|collecting\)return/)
  assert.match(source,/visiblePot\([^\n]*collecting\)/)
  assert.match(source,/collect=\{collecting\}/)
 }
 const editor=readFileSync(new URL('../../src/hand-replayer/HandReplayer.tsx',import.meta.url),'utf8')
 assert.match(editor,/!actor&&!ended&&!collecting/)
 const css=readFileSync(new URL('../../src/hand-replayer/replayer.css',import.meta.url),'utf8')
 assert.match(css,/hr-collect-chip \.55s \.3s/)
})
