"""Target-support opponent proposal for the existing N-owner external sampler.
Only updating-owner actions are fully enumerated, including zero target actions.
Opponent q has support exactly where sigma>0, so sigma/q remains unbiased for
CF values. This requires analytic lazy averages: sampled-average exploration is
NOT valid after removing zero target branches. No strategy key/action merge,
chance-law change, cutoff utility or row-cap increase is involved.
"""
from gto.qualification.multiplayer_joint import *

class ReachSparse(SparseJoint):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        if self.average_mode!='lazy' or self.proposal!='node':
            raise ValueError('target-support proposal requires analytic lazy averages and node proposal')
        self.identity.update(opponent_support='positive target only; all updating-owner actions enumerated',reach_source_sha256=sha(Path(__file__)))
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
            positive=target>0
            q=(1-self.epsilon)*target+self.epsilon*positive/positive.sum()
            if audit:choices=[(j,float(q[j])) for j in range(len(q)) if q[j]>0]
            else:
                u=stream.random();j=int(np.searchsorted(np.cumsum(q),u,side='right'));j=min(j,len(q)-1);choices=[(j,1.)]
            value=0.
            for j,samplingmass in choices:
                child=clone_native(self.native,self.game,deck,state);child.apply_action(actions[j]);r=logreach[:]
                r[p]=r[p]+math.log(target[j]) if target[j] else -math.inf
                m=memory[:]
                if len(actions)>1:m[p]=(key,j)
                childvalue=walk(child,r,logq+math.log(q[j]),loguniform-math.log(len(q)),eventmass*samplingmass,
                    random.Random(stream.getrandbits(128)) if audit else stream,m)
                value+=samplingmass*target[j]/q[j]*childvalue
            return float(value)
        state=self.native.NativeState(self.game)
        for c in deck[:2*self.N]:state.apply_action(c)
        walk(state,[0.]*self.N,0.,0.,1.,stream,[None]*self.N)
        if any(not np.all(np.isfinite(v)) for d in (grads,avgs) for v in d.values()):raise ArithmeticError('nonfinite sparse estimates; no clipping')
        return dict(grad=grads,avg=avgs,actions=acts,owners=owners,info=info,max_average_weight=maxavg,max_CF_scale=maxscale)
