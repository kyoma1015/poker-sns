const positions:Record<number,string[]>={2:['BTN/SB','BB'],3:['BTN','SB','BB'],4:['BTN','SB','BB','UTG'],5:['BTN','SB','BB','UTG','CO'],6:['BTN','SB','BB','UTG','HJ','CO'],7:['BTN','SB','BB','UTG','LJ','HJ','CO'],8:['BTN','SB','BB','UTG','UTG+1','LJ','HJ','CO'],9:['BTN','SB','BB','UTG','UTG+1','UTG+2','LJ','HJ','CO']}
export function positionName(n:number,button:number,seat:number):string{return positions[n]?.[((seat-button)%n+n)%n]??'—'}

/** Display only: preflop position order, with HERO optionally promoted to the first fieldset.
 * Never reorder the underlying seats or change the persisted button. */
export function setupSeatOrder(n:number,button:number,hero?:number):number[]{
 const first=n>3?3:0
 const order=Array.from({length:n},(_,i)=>(button+first+i)%n)
 return hero===undefined?order:[hero,...order.filter(i=>i!==hero)]
}
