// Test-only in-memory transport. No client library or environment credentials.
const calls: { name: string; args: unknown }[] = []
Object.assign(window, { qaRpcCalls: calls })
import {projectFrame} from '../../src/hand-replayer/persistence'
import {begin,move,type HandConfig} from '../../src/hand-replayer/hand'
const user = { id: 'qa-user' }
const authListeners=new Set<(event:string,session:{user:typeof user}|null)=>void>()
Object.assign(window,{qaReplayAuthEvent:(event:string)=>{for(const cb of authListeners)cb(event,event==='SIGNED_OUT'?null:{user})}})
const scenario=new URLSearchParams(location.search).get('case')
const config:HandConfig={seats:[{stack:100,committed:0,folded:false,reveal:'start',cards:['As','Kd']},{stack:100,committed:0,folded:false,reveal:'never'}],button:0,hero:0,sb:1,bb:2,ante:0,anteMode:'bb'}
const first=begin(config)
const saved={id:'qa-hand',title:'QA保存ハンド',payload:{version:1,unit:'chips' as const,config,frames:[first,move(first,'fold',0,'private thought')]},updated_at:'2026-12-10T00:00:00Z'}
const incomplete={...saved,id:'qa-incomplete',title:'QA未完了ハンド',payload:{...saved.payload,frames:[first]}}
const replayScenario=scenario==='replayer-post'||scenario==='timeline-replay'

const guest = new URLSearchParams(location.search).get('case') === 'replayer'
export const supabase = {
  auth: {
    onAuthStateChange: (callback: (event: string, session: { user: typeof user } | null) => void) => {
      let active = true
      authListeners.add(callback)
      queueMicrotask(() => { if (active) callback('INITIAL_SESSION', guest ? null : { user }) })
      return { data: { subscription: { unsubscribe: () => { active = false;authListeners.delete(callback) } } } }
    },
    getUser: async () => ({ data: { user: guest ? null : user }, error: null }),
    getSession: async () => ({ data: { session: guest ? null : { user } }, error: null }),
  },
  from: (table: string) => {
    if(replayScenario&&table==='hand_replayer_drafts'){
      let single=false
      const query:any=new Proxy({}, {get:(_,key)=>key==='then'?(resolve:(value:unknown)=>void)=>Promise.resolve({data:single?saved:[saved,incomplete],error:null}).then(resolve):(..._args:unknown[])=>{if(key==='single')single=true;return query}})
      return query
    }
    const query: any = new Proxy({}, { get: (_, key) => key === 'then'
      ? (resolve: (value: unknown) => void) => Promise.resolve({ data: [], error: null }).then(resolve)
      : () => query })
    return query
  },
  rpc: async (name: string, args: unknown) => { calls.push({ name, args }); return { data: name==='hand_replayer_publish'?'qa-replay-post':name==='hand_replayer_list_drafts'&&replayScenario?[saved,incomplete]:name==='hand_replayer_save_draft'&&replayScenario?saved:name==='hand_replayer_public_frames'&&scenario?.startsWith('public-replay')?saved.payload.frames.map(f=>({...projectFrame(f,config.hero,config.button,true),bb:config.bb,...(scenario==='public-replay-legacy'?{}:{unit:scenario==='public-replay-bb'?'bb':'chips'})})):[], error: null } },
}
