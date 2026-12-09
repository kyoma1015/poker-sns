import {useLayoutEffect,useRef} from 'react'
import {drawReplayTable,replayTableSummary,TABLE_WIDTH,TABLE_HEIGHT,type ReplayTableModel} from './replayTable'
import {COLLECTION_MS} from './replayPresentation'
export function ReplayTableView({model,frame,note}:{model:ReplayTableModel;frame:object;note?:string}){
 const ref=useRef<HTMLCanvasElement>(null)
 const phase=useRef<{frame:object;collecting:boolean;paying:boolean;settled:boolean;start:number}|null>(null)
 useLayoutEffect(()=>{
 const canvas=ref.current,ctx=canvas?.getContext('2d');if(!canvas||!ctx)return
 const old=phase.current
 if(!old||old.frame!==frame||old.collecting!==model.collecting||old.paying!==model.paying||old.settled!==model.settled)phase.current={frame,collecting:model.collecting,paying:model.paying,settled:model.settled,start:performance.now()}
 const start=phase.current!.start,ms=model.collecting||model.paying?COLLECTION_MS:350
 let raf=0
 const tick=(now:number)=>{const progress=Math.min(1,Math.max(0,(now-start)/ms));ctx.setTransform(canvas.width/TABLE_WIDTH,0,0,canvas.height/TABLE_HEIGHT,0,0);drawReplayTable(ctx,model,progress);if(progress<1)raf=requestAnimationFrame(tick)}
 tick(performance.now());return()=>cancelAnimationFrame(raf)
 })
 const s=replayTableSummary(model)
 return <div className="hr-table-shell" style={{borderRadius:18,overflow:'hidden',textAlign:'center',color:'white',maxWidth:540,margin:'auto'}}>
 <canvas ref={ref} width={1080} height={1080} style={{width:'100%',height:'auto',display:'block'}} role="img" aria-label={['POT '+s.pot,s.action,...s.players.map(p=>p.title+' '+p.stack+' '+p.cards.map(c=>c??'伏せカード').join(' ')+(p.award?' WIN '+p.award:''))].join(' / ')}/>
 {note&&<div style={{background:'#203239',margin:8,padding:10,borderRadius:8,textAlign:'left',whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>💭 {note}</div>}
 </div>
}
