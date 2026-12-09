import type {SupabaseClient} from '@supabase/supabase-js'
import {finish,closeStreet} from './hand'
import type {Frame,HandConfig} from './hand'
import {publicSeat} from './core'
export type DraftPayload={version:1;config:HandConfig;frames:Frame[]}
export type SavedHand={id:string;title:string;payload:DraftPayload;updated_at:string}
export function projectFrame(f:Frame,hero:number,button:number,includeNote=false){
 const ended=f.round.next<0&&(f.street===3||f.round.players.filter(p=>!p.folded).length===1)
 return {hero,button,street:f.street,board:[...f.board],next:f.round.next,
 players:f.round.players.map(p=>({...publicSeat(p,ended),paid:p.paid})),
 label:f.label,note:includeNote?f.note:''}
}
// Owner-only CRUD. RLS is authoritative; never accept an owner ID from callers.
export function draftStore(client:SupabaseClient){
 const table=()=>client.from('hand_replayer_drafts')
 return {
 async list():Promise<SavedHand[]>{
 const {data,error}=await table().select('id,title,payload,updated_at').order('updated_at',{ascending:false}).limit(100)
 if(error)throw error
 return data as SavedHand[]
 },
 async save(title:string,payload:DraftPayload,id?:string):Promise<SavedHand>{
 if(!title.trim()||title.length>120||payload.frames.length>500)throw Error('Invalid draft')
 const last=payload.frames[payload.frames.length-1]
 let settlement: {awards:number[];unresolved:number;refunds:number[]}|undefined
 if(last&&last.round.next<0&&(last.street===3||last.round.players.filter(p=>!p.folded).length===1)){
 const result=finish(payload.config,last)
 const closed=closeStreet(last.round)
 settlement={...result,refunds:last.round.players.map((p,i)=>p.committed-closed.players[i].committed)}
 }
 const row={title:title.trim(),payload:{...payload,settlement},updated_at:new Date().toISOString()}
 const query=id?table().update(row).eq('id',id):table().insert(row)
 const {data,error}=await query.select('id,title,payload,updated_at').single()
 if(error)throw error
 return data as SavedHand
 },
 async remove(id:string){
 const {data,error}=await table().delete().eq('id',id).select('id').single()
 if(error||!data)throw error??Error('Draft not found')
 }
 }
}
