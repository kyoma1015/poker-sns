// Integer-chip NLH accounting primitives. No UI or database dependencies.
export type Reveal = 'start' | 'showdown' | 'never'
export type Seat = { stack: number; unknownStack?: boolean; name?: string; committed: number; antePaid?: number; folded: boolean; cards?: string[]; reveal: Reveal }
export type Pot = { amount: number; eligible: number[] }
export function sidePots(seats: readonly Seat[]): Pot[] {
  if (seats.length < 2 || seats.length > 9 || seats.some(s => !Number.isSafeInteger(s.committed) || s.committed < 0)) throw new Error('Invalid contributions')
  if (!Number.isSafeInteger(seats.reduce((n,s)=>n+s.committed,0))) throw new Error('Chip overflow')
  const bets=seats.map(s=>s.committed-(s.antePaid??0))
  if(seats.some((s,i)=>!Number.isSafeInteger(s.antePaid??0)|| (s.antePaid??0)<0||bets[i]<0))throw Error('Invalid ante')
  const ante=seats.reduce((n,s)=>n+(s.antePaid??0),0)
  const levels = [...new Set(bets.filter(n=>n>0))].sort((a,b)=>a-b)
  let previous=0
  const pots=levels.map(level=>{
    const contributors=seats.map((_s,i)=>bets[i]>=level?i:-1).filter(i=>i>=0)
    const amount=(level-previous)*contributors.length
    previous=level
    return {amount,eligible:contributors.filter(i=>!seats[i].folded)}
  })
  if(ante){const eligible=seats.map((s,i)=>s.folded?-1:i).filter(i=>i>=0);if(pots.length&&eligible.length===pots[0].eligible.length&&eligible.every((i,j)=>i===pots[0].eligible[j]))pots[0].amount+=ante;else pots.unshift({amount:ante,eligible})}
  // Adjacent contribution layers with identical live eligibility are one pot.
  const merged: Pot[]=[]
  for(const pot of pots){const last=merged[merged.length-1];if(last&&last.eligible.length===pot.eligible.length&&last.eligible.every((i,j)=>i===pot.eligible[j]))last.amount+=pot.amount;else merged.push(pot)}
  return merged
}
// Return unmatched excess before settling pots; never infer a winner from unknown cards.
export function refundUncalled(seats: readonly Seat[]): Seat[] {
  const result=seats.map(s=>({...s}))
  const order=result.map((s,i)=>({i,n:s.committed-(s.antePaid??0)})).sort((a,b)=>b.n-a.n)
  if(order.length<2) throw new Error('At least two seats required')
  const excess=order[0].n-order[1].n
  if(excess>0){const s=result[order[0].i];s.committed-=excess;s.stack+=excess}
  return result
}
export function publicSeat(seat: Seat, ended: boolean): Seat {
  const {stack,committed,folded,reveal,unknownStack,name}=seat
  return {stack,committed,folded,reveal,unknownStack,name,...(reveal==='start'||(reveal==='showdown'&&ended&&!folded)?{cards:seat.cards?.slice()}: {})}
}
export function replayDelay(note: string, speed=1, charactersPerSecond=6, label=''): number {
  if(!Number.isFinite(speed)||speed<=0||!Number.isFinite(charactersPerSecond)||charactersPerSecond<=0) throw new Error('Invalid playback speed')
  return ((label==='FOLD'?650:1400)+Array.from(note.trim()).length*1000/charactersPerSecond)/speed
}
export function validateCards(seats: readonly Seat[], board: readonly string[]): void {
  const cards=[...board,...seats.flatMap(s=>s.cards??[])]
  if(board.length>5||seats.some(s=>s.cards?.length!==2&&(s.reveal!=='never'||(s.cards?.length??0)!==0))||cards.some(c=>!/^[AKQJT2-9][shdc]$/.test(c))||new Set(cards).size!==cards.length) throw new Error('Invalid or duplicate cards')
}
