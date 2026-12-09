export type ReplayUnit='bb'|'chips'
export const suits:Record<string,string>={s:'♠',h:'♥',d:'♦',c:'♣'}
export const colors:Record<string,string>={s:'#222936',h:'#dc354c',d:'#2675d9',c:'#15955c'}
export function formatReplayAmount(n:number,bb:number,unit:ReplayUnit){return unit==='bb'&&Number.isSafeInteger(bb)&&bb>0?Number((n/bb).toFixed(2))+' BB':n.toLocaleString()+' 点'}
export function seatAngle(i:number,hero:number,count:number){return (i-hero)*2*Math.PI/count}
export const streetNames=['PREFLOP','FLOP','TURN','RIVER']
