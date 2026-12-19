"""Public committed-chip control variate for N-owner external sampling.
Estimator only: b + sigma(a)/q(a)*(child-b); expectation is unchanged because
sum sigma=sum q=1. b uses current public committed chips, no future/opponent
private information. Raw estimates are integrated before existing CFR+ clip.
Original sampler, chance, average, reach, budgets and transactional rollback stay.
"""
from pathlib import Path
from gto.qualification.multiplayer_joint import *
from gto.qualification.stream_multiplayer import Stratified

class FoldBaseline(SparseJoint):
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs)
  self.identity.update(baseline='public negative committed owner chips',baseline_source_sha256=sha(Path(__file__)))
 def collect(self,owner,deck,stream,pi,*,audit=False,budget=None):
     """Rawlinear estimators; audit enumeratesqchoices with their samplingmass."""
     if type(owner) is not int or not 0<=owner<self.N:raise ValueError('updating owner')
     if budget is None:budget=dict(nodes=0,start=time.monotonic())
     grads={};avgs={};acts={};owners={};info={};maxavg=0.;maxscale=0.
     def add(dst,k,v):
         if k not in dst:dst[k]=np.zeros(len(v))
         dst[k]+=v
     def walk(state,logreach,logq,loguniform,eventmass,stream,memory):
         nonlocal maxavg,maxscale
         budget['nodes']+=1
         if budget['nodes']>self.max_nodes or time.monotonic()-budget['start']>self.max_seconds:raise ValueError('sparse node/timecap; incompletebatch')
         while state.is_chance_node() and not state.is_terminal():state.apply_action(deck[2*self.N+len(state.audit()['board'])])
         if state.is_terminal():
             values=np.array(state.returns(),dtype=float)/self.identity['config']['rules']['bb']
             if values.shape!=(self.N,) or not np.all(np.isfinite(values)):raise ValueError('finite N-dimensional nativeutility')
             return float(values[owner])
         o=observation(state);key=sparse_key(o);p=o.actor;actions=scoped_actions(o,self.action_scope)
         if key in self.actions and self.actions[key]!=actions:raise ValueError('sparse actionidentity changed')
         acts[key]=actions;owners[key]=p
         if self.average_mode=='lazy' and len(actions)>1:
             entry=dict(parent=memory[p],mass=self.own_chance_mass(o))
             if key in info and info[key]!=entry:raise ValueError('own perfectrecall/mass changed')
             info[key]=entry
         target=np.asarray(pi.get(key,np.ones(len(actions))/len(actions)),dtype=float)
         if target.shape!=(len(actions),) or not np.all(np.isfinite(target)) or np.any(target<0) or abs(target.sum()-1)>1e-12:raise ValueError('fixed normalized targetpolicy')
         if p==owner:
             values=[]
             for action_index,(a,prob) in enumerate(zip(actions,target)):
                 child=clone_native(self.native,self.game,deck,state);child.apply_action(a);r=logreach[:]
                 r[p]=r[p]+math.log(prob) if prob else -math.inf
                 m=memory[:]
                 if len(actions)>1:m[p]=(key,action_index)
                 values.append(walk(child,r,logq,loguniform,eventmass,random.Random(stream.getrandbits(128)),m))
             value=float(target@values)
             scale=math.exp(math.fsum(logreach[i] for i in range(self.N) if i!=owner)-logq) if all(logreach[i]!=-math.inf for i in range(self.N) if i!=owner) else 0.
             maxscale=max(maxscale,scale);add(grads,key,eventmass*scale*(np.array(values)-value));return value
         weight=math.exp(logreach[p]-logq) if logreach[p]!=-math.inf else 0.
         maxavg=max(maxavg,weight);add(avgs,key,eventmass*weight*target)
         if self.proposal=='node':mix=1-self.epsilon;uniform=self.epsilon
         else:
             # Posterior of a once-per-trajectory target/uniform mixture.
             # q(prefix)=(1-eps)*product(target)+eps*product(uniform).
             lp=math.fsum(logreach[i] for i in range(self.N) if i!=owner) if all(logreach[i]!=-math.inf for i in range(self.N) if i!=owner) else -math.inf
             a=math.log1p(-self.epsilon)+lp if self.epsilon<1 else -math.inf;b=math.log(self.epsilon)+loguniform
             top=max(a,b);den=math.exp(a-top)+math.exp(b-top);mix=math.exp(a-top)/den;uniform=math.exp(b-top)/den
         q=mix*target+uniform/len(target)
         if audit:choices=[(j,float(q[j])) for j in range(len(q))]
         else:
             u=stream.random();j=int(np.searchsorted(np.cumsum(q),u,side='right'));j=min(j,len(q)-1);choices=[(j,1.)]
         baseline=-(o.live[owner]+o.dead[owner])/self.identity['config']['rules']['bb']
         value=0.
         for j,samplingmass in choices:
             child=clone_native(self.native,self.game,deck,state);child.apply_action(actions[j]);r=logreach[:]
             r[p]=r[p]+math.log(target[j]) if target[j] else -math.inf
             m=memory[:]
             if len(actions)>1:m[p]=(key,j)
             childvalue=walk(child,r,logq+math.log(q[j]),loguniform-math.log(len(q)),eventmass*samplingmass,
                 random.Random(stream.getrandbits(128)) if audit else stream,m)
             value+=samplingmass*(baseline+target[j]/q[j]*(childvalue-baseline))
         return float(value)
     state=self.native.NativeState(self.game)
     for c in deck[:2*self.N]:state.apply_action(c)
     walk(state,[0.]*self.N,0.,0.,1.,stream,[None]*self.N)
     if any(not np.all(np.isfinite(v)) for d in (grads,avgs) for v in d.values()):raise ArithmeticError('nonfinite sparse estimates; no clipping')
     return dict(grad=grads,avg=avgs,actions=acts,owners=owners,info=info,max_average_weight=maxavg,max_CF_scale=maxscale)

class IntegratedBaseline(Stratified,FoldBaseline):
 """Original chance integration plus unbiased CV on every draw."""
 pass
