"""Reproduce bounded sameCPU all-seat52card unilateral probes; no GTO certificate."""
import argparse,hashlib,json,math,random,resource,time
from pathlib import Path
import numpy as np
from gto.qualification.build import load
from gto.qualification.multiplayer_joint import SparseJoint,scoped_actions
from gto.qualification.multiplayer_scope import OfflineProfile,replay
from gto.native.training import NativeGame

def interval(v,lo,hi,events):
 n=len(v);m=math.fsum(v)/n;var=math.fsum((x-m)**2 for x in v)/(n-1);L=math.log(2/(.001/events))
 r=math.sqrt(2*var*L/n)+7*(hi-lo)*L/(3*(n-1))
 return dict(n=n,mean=m,variance=var,radius=r,interval=[max(lo,m-r),min(hi,m+r)])

def attack(o,kind):
 legal=o.actions;raises=[a for a in legal if a not in (0,1)]
 if kind=='fold':chosen=0 if 0 in legal else 1
 else:
  ranks=sorted(c//4 for c in o.own);strong=(ranks[0]==ranks[1] and ranks[0]>=8) or ranks==[11,12]
  if not strong:chosen=0 if 0 in legal else 1
  else:chosen=max(raises) if raises else 1
 return {chosen:1.}

def run(build,out,pure_seconds,worlds):
 _,native=load(build);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 if (out/'native.json').exists():raise FileExistsError('fresh result directory required')
 results=[];began=time.monotonic();events=1000
 for n in (3,6,9):
  game=NativeGame([100-20*(p%3) for p in range(n)],bba=2,rake_num=1,rake_den=20)
  for seed in (17124101,17124102):
   solvers=[];training=[]
   for active in (False,True):
    q=SparseJoint(native,game,seed=seed,average_mode='lazy',active_rows=active,max_infosets=20000)
    pure=0.;stop='CPU_BUDGET';curve=[]
    while pure<pure_seconds:
     start=time.process_time();oldrng=q.rng.getstate();oldt=q.t;oldrows=len(q.actions)
     try:step=q.step()
     except ValueError as e:
      pure+=time.process_time()-start;stop=str(e)
      if q.rng.getstate()!=oldrng or q.t!=oldt or len(q.actions)!=oldrows:raise ValueError('cap rollback mismatch')
      break
     pure+=time.process_time()-start
     if q.t%32==0:curve.append(dict(updates=q.t,pure_CPU=pure,rows=len(q.actions)))
    solvers.append(q);training.append(dict(active_rows=active,pure_CPU=pure,updates=q.t,rows=len(q.actions),stop=stop,curve=curve,policy_digest=q.policy_digest,source_SHA=q.identity['source_sha256'],native_SHA=q.identity['native_binary_sha256']))
   frozen=[q.profile() for q in solvers];before=[q.state()['digest'] for q in solvers]
   arrays=[[[] for _ in range(1+2*n)] for _ in range(2)];master=random.Random(202612180000+n*100+seed);started=time.process_time()
   profiles=[]
   for base in frozen:
    group=[base]
    for seat in range(n):
     for kind in ('fold','valuejam'):
      def provider(o,seat=seat,kind=kind,base=base):return attack(o,kind) if o.actor==seat else base.response.provider(o)
      group.append(OfflineProfile(game,provider,players=n,provider_digest=hashlib.sha256((base.identity['provider_digest']+f'fixed:{seat}:{kind}').encode()).hexdigest()))
    profiles.append(group)
   for _ in range(worlds):
    deck=master.sample(range(52),52);tape=master.getrandbits(128)
    for i,group in enumerate(profiles):
     for j,p in enumerate(group):
      value=np.array(replay(native,game,p,deck=deck,seed=tape)['net_chips'])/2
      arrays[i][j].append(value)
   if before!=[q.state()['digest'] for q in solvers]:raise ValueError('evaluation mutated selected strategy')
   evaluations=[];paired=[]
   for i in range(2):
    base=np.asarray(arrays[i][0]);deviations=[]
    for seat in range(n):
     for offset,kind in enumerate(('fold','valuejam')):
      gains=np.asarray(arrays[i][1+2*seat+offset])[:,seat]-base[:,seat]
      deviations.append(dict(seat=seat,attack=kind,gain=interval(gains,-sum(game.stacks)/2,sum(game.stacks)/2,events)))
    evaluations.append(dict(active_rows=bool(i),seat_EV=[interval(base[:,p],-game.stacks[p]/2,(sum(game.stacks)-game.stacks[p])/2,events) for p in range(n)],fixed_unilateral=deviations))
   for j in range(2*n):
    seat=j//2;control=np.asarray(arrays[0][j+1])[:,seat]-np.asarray(arrays[0][0])[:,seat];candidate=np.asarray(arrays[1][j+1])[:,seat]-np.asarray(arrays[1][0])[:,seat]
    paired.append(dict(seat=seat,attack=('fold','valuejam')[j%2],gain_change=interval(candidate-control,-sum(game.stacks),sum(game.stacks),events)))
   record=dict(players=n,seed=seed,training=training,evaluation_CPU=time.process_time()-started,evaluation=evaluations,paired_gain_change=paired,worlds=worlds,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,full_native_BR_upper=None,formal_acceptance=0,verified_strategies=0,scope='uniform52 native payoff and all seats fixed lawful attacks; restricted preflop training and check/call continuation, NOT complete BR')
   results.append(record);(out/'native.json').write_text(json.dumps(dict(records=results,wall_seconds=time.monotonic()-began),indent=2)+'\n');print(json.dumps(dict(players=n,seed=seed,updates=[r['updates'] for r in training],rows=[r['rows'] for r in training],evaluation_CPU=record['evaluation_CPU'])),flush=True)
 return results
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--build',required=True);p.add_argument('--out',required=True);p.add_argument('--pure-seconds',type=float,default=15);p.add_argument('--worlds',type=int,default=512);a=p.parse_args()
 if not 1<=a.pure_seconds<=300 or not 2<=a.worlds<=32768:raise ValueError('bounded native pilot')
 run(a.build,a.out,a.pure_seconds,a.worlds)
