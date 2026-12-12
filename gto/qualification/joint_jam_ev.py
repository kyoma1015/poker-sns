"""Fast full-physical conditional jam EV for a supplied frozen causal HU50 policy.

Integrate the opponent's fold/call exactly, including card-removable history
likelihood and the conditional mass of every hero suit combo. Only board
equity conditional on a call is simulated. The bounded 53-bit grid TV error
is added to the interval. No optimizer, surrogate policy or storage writes.
"""
import ctypes as C
from fractions import Fraction as F
import hashlib,itertools,math,subprocess,tempfile,time
from pathlib import Path
import numpy as np
from gto.qualification import frozen_all_action_ev as base,archived_integer_ev as integer,measured_ev as ev

_LIB=None
CONTEXTS={'rfi':(), 'vs_open3p5':(9,), 'vs_3bet10p5':(8,23)}
DELTA=F(1,8000)/(2*3*169)

def build():
    global _LIB
    if _LIB is None:
        with tempfile.TemporaryDirectory(prefix='gto-joint-jam-') as tmp:
            out=Path(tmp)/'jam.so'
            subprocess.run(['c++','-std=c++17','-O3','-fno-fast-math','-ffp-contract=off','-shared','-fPIC',
                            str(Path(__file__).with_name('joint_jam_ev_core.cc')),'-o',str(out)],check=True)
            lib=C.CDLL(str(out))
            lib.joint_equity_counts.argtypes=[C.POINTER(C.c_int),C.POINTER(C.c_double),C.c_int,C.c_uint64,C.c_uint64,C.POINTER(C.c_uint64)]
            lib.joint_equity_counts.restype=C.c_int;_LIB=lib
    return _LIB

def native_counts(hands,cdf,n,seed):
    if (type(n) is not int or not 1<=n<=2**25 or type(seed) is not int or not 0<=seed<2**64
        or not 1<=len(hands)<=15925 or len(cdf)!=len(hands)
        or any(len(h)!=4 or len(set(h))!=4 or any(type(c) is not int or not 0<=c<52 for c in h) for h in hands)
        or len(set(map(tuple,hands)))!=len(hands)
        or any(not math.isfinite(x) or not 0<=x<=1 for x in cdf)
        or any(a>b for a,b in zip(cdf,cdf[1:])) or cdf[-1]!=1.):
        raise ValueError('bounded physical private pairs and normalized CDF')
    cards=np.ascontiguousarray(hands,dtype=np.int32).ravel()
    cdf=(C.c_double*len(cdf))(*cdf);out=(C.c_uint64*2)()
    rc=build().joint_equity_counts(cards.ctypes.data_as(C.POINTER(C.c_int)),cdf,len(hands),n,seed,out)
    if rc:raise ValueError('joint equity kernel '+str(rc))
    return int(out[0]),int(out[1])

def table(native,game,policy,prefix):
    from gto.qualification.multiplayer_joint import observation
    hero,acts,pairs,weights=base.posterior(native,game,policy,prefix)
    if 102 not in acts:raise ValueError('legal HU50 all-in required')
    jam_prefix=tuple(prefix)+(102,);call_probs=[];profit=None
    for other in pairs:
        own=next(itertools.combinations([c for c in range(52) if c not in other],2))
        deck=list(own+other if hero==0 else other+own)
        s=base.prepare_state(native,game,deck,jam_prefix)
        if s.is_terminal() or s.is_chance_node() or s.current_player()!=1-hero or set(s.legal_actions())!={0,1}:
            raise ValueError('HU jam must yield terminal fold/call response')
        o=observation(s);call_probs.append(base.exact_row(policy,o)[o.actions.index(1)])
        s.apply_action(0)
        if not s.is_terminal():raise ValueError('opponent fold must settle')
        v=F(int(s.returns()[hero]),2)
        if profit is None:profit=v
        if profit!=v or not 0<=v<=50:raise ValueError('public fold profit changed')
    s=base.prepare_state(native,game,list(range(52)),jam_prefix);s.apply_action(1)
    if list(s.audit()['remaining'])!=[0,0] or list(s.audit()['live'])!=[100,100]:
        raise ValueError('call must commit both equal stacks')
    return hero,pairs,weights,tuple(call_probs),profit

def cell(group,pairs,weights,calls,profit,*,n,seed,delta=DELTA):
    if (type(n) is not int or not 2<=n<=2**25 or not 0<delta<1
        or len(pairs)!=len(weights) or len(pairs)!=len(calls)
        or not group or len(set(map(tuple,group)))!=len(group)
        or len(set(map(tuple,pairs)))!=len(pairs)
        or any(len(h)!=2 or len(set(h))!=2 or any(type(c) is not int or not 0<=c<52 for c in h) for h in list(group)+list(pairs))
        or any(type(w) is not int or w<0 for w in weights)
        or any(not 0<=F(c)<=1 for c in calls) or not 0<=F(profit)<=50):
        raise ValueError('valid predeclared joint conditional law')
    total=0;mass=[];hands=[];positive=0
    for own in group:
        own=tuple(own)
        for other,w,c in zip(pairs,weights,calls):
            if not w or set(own).intersection(other):continue
            total+=w;positive+=1
            q=w*F(c)
            if q:mass.append(q);hands.append(own+tuple(other))
    if not total:return dict(status='UNKNOWN_ZERO_RANGE',EV=None,formal_precision_pass=False,n=0)
    cm=sum(mass)/F(total);profit=F(profit)
    if not cm:
        a,b=ev.outward(profit,False),ev.outward(profit,True)
        return dict(status='EXACT_FOLD_MASS',EV=float(profit),interval=[a,b],halfwidth=0.,
                    n=0,call_mass=0.,exact=True,proposal_precision_pass=True,formal_precision_pass=False)
    grid,tv=integer.grid(integer.integer_weights(mass))
    w,t=native_counts(hands,grid,n,seed);mean,var=ev.moments(n,w,t)
    value=(1-cm)*profit+cm*(100*mean-50)
    r=100*cm*(ev.radius(n,var,F(delta)/2)+tv)
    lo=max((1-cm)*profit-50*cm,value-r);hi=min((1-cm)*profit+50*cm,value+r)
    a,b=ev.outward(lo,False),ev.outward(hi,True);mid=a+(b-a)/2;hw=math.nextafter(max(mid-a,b-mid),math.inf)
    return dict(status='JOINT_PHYSICAL_JAM',EV=mid,interval=[a,b],halfwidth=hw,n=n,
                call_mass=float(cm),physical_pairs=positive,positive_call_pairs=len(hands),
                sample_variance=float(10000*cm*cm*var),CDF_bias_upper=ev.outward(100*cm*tv,True),
                exact=False,proposal_precision_pass=hw<=.05,formal_precision_pass=False)

def evaluate(native,game,policy,*,expected_digest,context,labels,n,seed,max_samples):
    from gto.abstract.model import CLASSES,classes
    if policy.policy_digest!=expected_digest or context not in CONTEXTS:
        raise ValueError('exact frozen policy and declared context')
    labels=tuple(labels)
    if (not labels or len(set(labels))!=len(labels) or not set(labels)<=set(CLASSES)
        or type(n) is not int or not 2<=n<=2**25 or type(seed) is not int
        or type(max_samples) is not int or n*len(labels)>max_samples):
        raise ValueError('bounded fixed sample family')
    start=time.monotonic();hero,pairs,weights,calls,profit=table(native,game,policy,CONTEXTS[context])
    groups=dict(zip(CLASSES,classes()));rows={}
    for label in labels:
        s=int.from_bytes(hashlib.sha256(f'joint-physical-jam-v1:{seed}:{context}:{label}'.encode()).digest()[:8],'big')
        rows[label]=cell(groups[label],pairs,weights,calls,profit,n=n,seed=s)
    if policy.policy_digest!=expected_digest:raise ValueError('policy changed')
    return dict(context=context,hero=hero,policy_digest=expected_digest,rows=rows,
                samples=sum(r['n'] for r in rows.values()),precision_cells=sum(r.get('proposal_precision_pass',False) for r in rows.values()),
                seconds=time.monotonic()-start,formal_pass=False,formal_precision_cells=0,learning_updates=0)
