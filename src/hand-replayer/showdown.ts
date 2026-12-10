import {sidePots, type Seat} from './core'
const ranks='23456789TJQKA'
function five(cards: string[]): number {
 const r=cards.map(c=>ranks.indexOf(c[0])+2).sort((a,b)=>b-a)
 const counts=new Map<number,number>()
 for(const v of r) counts.set(v,(counts.get(v)??0)+1)
 const groups=[...counts].sort((a,b)=>b[1]-a[1]||b[0]-a[0])
 const flush=cards.every(c=>c[1]===cards[0][1])
 const straight=counts.size===5?(r[0]-r[4]===4?r[0]:r.join(',')==='14,5,4,3,2'?5:0):0
 let category=0, keys=r
 if(flush&&straight){category=8;keys=[straight]}
 else if(groups[0][1]===4){category=7;keys=groups.map(g=>g[0])}
 else if(groups[0][1]===3&&groups[1][1]===2){category=6;keys=groups.map(g=>g[0])}
 else if(flush)category=5
 else if(straight){category=4;keys=[straight]}
 else if(groups[0][1]===3){category=3;keys=groups.map(g=>g[0])}
 else if(groups[0][1]===2&&groups[1][1]===2){category=2;keys=groups.map(g=>g[0])}
 else if(groups[0][1]===2){category=1;keys=groups.map(g=>g[0])}
 return [category,...keys,...Array(5).fill(0)].slice(0,6).reduce((a,b)=>a*15+b,0)
}
export function rankSeven(cards: readonly string[]): number {
 if(cards.length!==7||new Set(cards).size!==7||cards.some(c=>!/^[AKQJT2-9][shdc]$/.test(c)))throw new Error('Invalid seven cards')
 let best=0
 for(let i=0;i<7;i++)for(let j=i+1;j<7;j++)best=Math.max(best,five(cards.filter((_,k)=>k!==i&&k!==j)))
 return best
}
// Unknown contested pots remain unresolved; no fabricated result.
export function settlePots(seats: readonly Seat[], board: readonly string[], button: number, choices: Record<number,number[]> = {}) {
 if(!Number.isInteger(button)||button<0||button>=seats.length)throw new Error('Invalid button')
 const cards=[...board,...seats.flatMap(s=>s.cards??[])]
 if(new Set(cards).size!==cards.length||cards.some(c=>!/^[AKQJT2-9][shdc]$/.test(c)))throw new Error('Invalid cards')
 const awards=seats.map(()=>0)
 let unresolved=0
 for(const [potIndex,pot] of sidePots(seats).entries()){
  let winners=pot.eligible
  if(!winners.length){unresolved+=pot.amount;continue}
  if(winners.length>1){
   if(board.length!==5||winners.some(i=>seats[i].cards?.length!==2)){
    const selected=choices[potIndex];if(!selected?.length){unresolved+=pot.amount;continue}
    if(new Set(selected).size!==selected.length||selected.some(i=>!winners.includes(i)))throw Error('Invalid manual winners');winners=[...selected]
   }else{
   const scores=winners.map(i=>rankSeven([...board,...seats[i].cards!]))
   const best=Math.max(...scores)
   winners=winners.filter((_,i)=>scores[i]===best)
   }
  }
  winners.sort((a,b)=>(a-button-1+seats.length)%seats.length-(b-button-1+seats.length)%seats.length)
  const share=Math.floor(pot.amount/winners.length)
  winners.forEach((i,j)=>awards[i]+=share+(j<pot.amount%winners.length?1:0))
 }
 return {awards,unresolved}
}
