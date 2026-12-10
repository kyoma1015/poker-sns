import type {Seat} from './core'
export type Action='fold'|'check'|'call'|'raise'|'all-in'
export type Player=Seat & {paid:number; actedAt:number|null}
export type Round={players:Player[]; high:number; minRaise:number; next:number; pending:number[]}
const live=(p:Player)=>!p.folded&&(p.unknownStack===true||p.stack>0)
function advance(s:Round,after:number):Round{
 s.pending=s.pending.filter(i=>live(s.players[i]))
 const active=s.players.filter(live)
 if(s.players.filter(p=>!p.folded).length<=1)s.pending=[]
 else if(active.length===1)s.pending=s.pending.filter(i=>s.players[i].paid<s.high)
 s.next=-1
 for(let k=1;k<=s.players.length;k++){const i=(after+k)%s.players.length;if(s.pending.includes(i)){s.next=i;break}}
 return s
}
export function startRound(seats:readonly Seat[],button:number,sb:number,bb:number,ante=0,anteMode:'bb'|'each'='bb',preflop=true):Round{
 if(seats.length<2||seats.length>9||!Number.isInteger(button)||button<0||button>=seats.length||![sb,bb,ante,...seats.flatMap(p=>[p.stack,p.committed])].every(n=>Number.isSafeInteger(n)&&n>=0)||sb<=0||bb<sb||!Number.isSafeInteger(seats.reduce((n,p)=>n+p.stack+p.committed,0)))throw new Error('Invalid setup')
 const players=seats.map(p=>({...p,paid:0,actedAt:null as number|null}))
 const n=players.length,small=n===2?button:(button+1)%n,big=(small+1)%n
 const post=(i:number,amount:number,blind:boolean)=>{const p=players[i],v=p.unknownStack?amount:Math.min(p.stack,amount);if(!p.unknownStack)p.stack-=v;p.committed+=v;if(blind)p.paid+=v;else p.antePaid=(p.antePaid??0)+v}
 if(preflop){if(anteMode==='each')players.forEach((_,i)=>post(i,ante,false));else post(big,ante,false);post(small,sb,true);post(big,bb,true)}
 return advance({players,high:preflop?bb:0,minRaise:bb,next:-1,pending:players.map((_,i)=>i)},preflop?big:button)
}
export function applyAction(old:Round,action:Action,target=0):Round{
 if(old.next<0)throw new Error('Round closed')
 const s:Round={...old,players:old.players.map(p=>({...p})),pending:[...old.pending]}
 const i=s.next,p=s.players[i],call=Math.max(0,s.high-p.paid),max=p.paid+p.stack
 const raiseOpen=(p.actedAt===null||s.high-p.actedAt>=s.minRaise)&&s.players.some((q,j)=>j!==i&&live(q))
 if(p.unknownStack&&action!=='fold')throw new Error('開始スタックを入力してください')
 let pay=0
 if(action==='fold')p.folded=true
 else if(action==='check'){if(call)throw new Error('Cannot check')}
 else if(action==='call'){if(!call)throw new Error('Nothing to call');pay=Math.min(call,p.stack)}
 else if(action==='raise'||action==='all-in'){
  const to=action==='all-in'?max:target
  if(!Number.isSafeInteger(to)||to>max||to<=p.paid)throw new Error('Invalid amount')
  if(to<=s.high){if(action!=='all-in')throw new Error('Not a raise')}
  else if(!raiseOpen||to-s.high<s.minRaise&&to!==max)throw new Error('Raise not permitted')
  pay=to-p.paid
 }else throw new Error('Unknown action')
 p.stack-=pay;p.paid+=pay;p.committed+=pay
 s.pending=s.pending.filter(j=>j!==i)
 if(p.paid>s.high){const increment=p.paid-s.high;if(increment>=s.minRaise)s.minRaise=increment;s.high=p.paid;s.pending=s.players.map((_,j)=>j).filter(j=>j!==i&&live(s.players[j])&&s.players[j].paid<s.high)}
 p.actedAt=s.high
 return advance(s,i)
}

 // Resolve an unknown actor without consuming a voluntary action.
export function resolveActorStack(old:Round,initial:number):Round{
 const i=old.next,p=old.players[i]
 if(!p?.unknownStack||!Number.isSafeInteger(initial)||initial<=0||initial<p.committed)throw Error('Invalid starting stack')
 const s:Round={...old,players:old.players.map((q,j)=>j===i?{...q,stack:initial-q.committed,unknownStack:false}:{...q}),pending:[...old.pending]}
 return advance(s,(i+s.players.length-1)%s.players.length)
}
