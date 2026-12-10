import React from 'react'
import { createRoot } from 'react-dom/client'
import { MemoryRouter } from 'react-router-dom'
import App from '../../src/App'
import Timeline from '../../src/Timeline'
import HandReplayer from '../../src/hand-replayer/HandReplayer'
import PublicReplay from '../../src/hand-replayer/PublicReplay'
import {ReplayTableView} from '../../src/hand-replayer/ReplayTableView'
import {drawReplayVideoTable} from '../../src/hand-replayer/exportVideo'
import type {ReplayTableModel} from '../../src/hand-replayer/replayTable'
import { InteractiveCard, InteractiveComposer } from '../../src/TimelineInteractive'

const kind = new URLSearchParams(location.search).get('case')
const item = { post_id: 'qa-poll', kind: 'poll' as const, options: ['A', 'B'], is_anonymous: kind === 'anonymous', closes_at: '2099-01-01T00:00:00Z' }
const result = { post_id: item.post_id, total_votes: 1, vote_counts: { 0: 1 }, my_option_index: 0, has_responded: true,
  voters: [{ option_index: 0, poker_id: 'qa-identity-secret', display_name: 'QA Named User' }], answers: [] }
const updated = async () => {}
const parityModel:ReplayTableModel={hero:0,button:0,bb:100,unit:'bb',street:3,board:['As','Kd','Qc','2s','3h'],next:0,label:'CALL',players:[{stack:800,committed:200,paid:100,folded:false,cards:['Ah','Ad']},{stack:800,committed:200,paid:100,folded:false}],result:{awards:[400,0],refunds:[0,0],unresolved:0},collecting:false,paying:false,settled:false}
function ReplayParityFixture(){
 const ref=React.useRef<HTMLCanvasElement>(null)
 React.useLayoutEffect(()=>{const canvas=ref.current!,ctx=canvas.getContext('2d')!;ctx.scale(1.5,1.5);drawReplayVideoTable(ctx,parityModel,1);canvas.dataset.ready='true'},[])
 return <><ReplayTableView frame={parityModel} model={parityModel}/><canvas data-video-reference="true" ref={ref} width={1080} height={1440} style={{display:'none'}}/></>
}

if(kind==='replayer') history.replaceState({}, '', '/tools/hand-replayer')
createRoot(document.getElementById('root')!).render(kind==='replayer-parity' ? <ReplayParityFixture/> : kind==='replayer' ? <App/> : kind?.startsWith('public-replay')?<div style={{width:240}}><PublicReplay postId="qa-replay-post"/></div>:kind==='replayer-post'?<MemoryRouter><HandReplayer/></MemoryRouter>: <MemoryRouter>
  {kind === 'anonymous' || kind === 'named' || kind === 'question'
    ? <InteractiveCard item={kind === 'question' ? { ...item, kind: 'question' } : item} result={result} onUpdated={updated} isOwner />
    : kind === 'standalone' ? <InteractiveComposer onCreated={updated} /> : <Timeline />}
</MemoryRouter>)
