// Test-only in-memory transport. No client library or environment credentials.
const calls: { name: string; args: unknown }[] = []
Object.assign(window, { qaRpcCalls: calls })
import {begin,move,type HandConfig} from '../../src/hand-replayer/hand'
const user = { id: 'qa-user' }
const scenario=new URLSearchParams(location.search).get('case')
const config:HandConfig={seats:[{stack:100,committed:0,folded:false,reveal:'start',cards:['As','Kd']},{stack:100,committed:0,folded:false,reveal:'never'}],button:0,hero:0,sb:1,bb:2,ante:0,anteMode:'bb'}
const first=begin(config)
const saved={id:'qa-hand',title:'QA保存ハンド',payload:{version:1,config,frames:[first,move(first,'fold',0,'private thought')]},updated_at:'2026-12-10T00:00:00Z'}
const incomplete={...saved,id:'qa-incomplete',title:'QA未完了ハンド',payload:{...saved.payload,frames:[first]}}
const replayScenario=scenario==='replayer-post'||scenario==='timeline-replay'

const guest = new URLSearchParams(location.search).get('case') === 'replayer'
export const supabase = {
  auth: {
    onAuthStateChange: (callback: (event: string, session: { user: typeof user } | null) => void) => {
      let active = true
      queueMicrotask(() => { if (active) callback('INITIAL_SESSION', guest ? null : { user }) })
      return { data: { subscription: { unsubscribe: () => { active = false } } } }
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
  rpc: async (name: string, args: unknown) => { calls.push({ name, args }); return { data: name==='hand_replayer_publish'?'qa-replay-post':[], error: null } },
}
