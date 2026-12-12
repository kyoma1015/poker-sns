"""Pinned HU50 class-projection EV, integer normalization and exact grid error.
No caller-supplied policy, sampler or archive. No training or publication.
Representative suit-symmetric projection, not full-policy provenance proof.
"""
from fractions import Fraction as F
import hashlib,itertools,math,random,time
from gto.qualification import archived_measured_169 as source, measured_ev as ev

def integer_weights(weights):
    """Preserve ratios exactly; one LCM rather than a rational sum per combo."""
    p=tuple(F(x) for x in weights)
    if not p or any(x<0 for x in p):raise ValueError('nonnegative exact weights')
    d=math.lcm(*(x.denominator for x in p))
    values=[x.numerator*(d//x.denominator) for x in p]
    g=math.gcd(*values)
    return tuple(x//g for x in values) if g else tuple(values)

def grid(masses):
    masses=tuple(masses)
    if not masses or any(type(x) is not int or x<0 for x in masses):raise ValueError('nonnegative integer masses required')
    z=sum(masses)
    if not z:raise ValueError('zero target range')
    acc=previous=error=0;cdf=[]
    for m in masses:
        acc+=m;edge=acc*ev.Q//z
        error+=abs(m*ev.Q-(edge-previous)*z)
        previous=edge;cdf.append(edge/ev.Q)
    return cdf,F(error,2*ev.Q*z)

def prepare(archive):
    from gto.abstract.model import CLASSES,classes
    groups={label:tuple(tuple(sorted(h)) for h in g) for label,g in zip(CLASSES,classes())}
    combos={h:i for i,g in enumerate(groups.values()) for h in g}
    if len(groups)!=169 or sum(map(len,groups.values()))!=1326 or set(combos)!=set(itertools.combinations(range(52),2)):
        raise ValueError('complete distinct physical combo map required')
    rfi=archive['contexts']['rfi'];jam=archive['contexts']['vs_3bet10p5']
    if set(rfi)!=set(groups) or set(jam)!=set(groups):raise ValueError('complete source class rows required')
    weights=integer_weights(source.frequency(rfi[k],8)*source.frequency(jam[k],102) for k in groups)
    cells={}
    for label,group in groups.items():
        own=group[0];pairs=list(itertools.combinations([c for c in range(52) if c not in own],2))
        masses=[weights[combos[p]] for p in pairs]
        if len(pairs)!=1225:raise ValueError('physical card removal failed')
        cells[label]=(own,pairs,masses) if any(masses) else None
    return cells

def evaluate(seed,*,labels,max_power,max_total_samples,family_delta=.000125):
    if (type(max_power) is not int or not 18<=max_power<=25 or type(max_total_samples) is not int
        or max_total_samples<1 or not 0<family_delta<=.000125):
        raise ValueError('explicit bounded confidence and work budget required')
    labels=tuple(labels)
    if not labels or len(set(labels))!=len(labels) or len(labels)>169 or len(labels)*2**max_power>max_total_samples:
        raise ValueError('predeclared family sample budget exceeded')
    tick=time.monotonic();archive=source.load_frequency(seed);cells=prepare(archive)
    if not set(labels)<=set(cells):raise ValueError('unknown hand class')
    setup=time.monotonic()-tick
    delta=F(family_delta)/(2*169)
    rows={k:dict(status='TRUE_ZERO_RANGE' if v is None else 'NOT_EVALUATED',EV=None,formal_precision_pass=False) for k,v in cells.items()}
    for label in labels:
        if cells[label] is None:continue
        own,pairs,masses=cells[label];cdf,tv=grid(masses)
        # Disjoint from the v1 run; confidence family explicitly separate.
        s=int.from_bytes(hashlib.sha256(f'archived-integer-v2:{seed}:{label}'.encode()).digest()[:8],'big')
        rng=random.Random(s);wins=ties=n=0;lo,hi=F(-50),F(50);trace=[]
        for k,p in enumerate(range(18,max_power+1),1):
            m=2**p-n
            w,t=ev.native_counts(own,pairs,cdf,m,rng.getrandbits(64))
            ev.moments(m,w,t);wins+=w;ties+=t;n+=m
            mean,var=ev.moments(n,wins,ties);spend=delta/(2*k*(k+1))
            radius=100*(ev.radius(n,var,spend)+tv)
            baseline=100*(ev.radius(n,n*mean*(1-mean)/(n-1),spend)+tv)
            value=100*mean-50
            lo=max(lo,value-radius);hi=min(hi,value+radius)
            if lo>hi:raise ValueError('incompatible simultaneous confidence intervals')
            a,b=ev.outward(lo,False),ev.outward(hi,True)
            mid=a+(b-a)/2;hw=math.nextafter(max(mid-a,b-mid),math.inf)
            trace.append(dict(n=n,sample_variance=float(var),halfwidth=hw,
                        measured_radius=ev.outward(radius,True),mean_only_radius=ev.outward(baseline,True)))
            if hw<=.05:break
        rows[label]=dict(status='MEASURED_INTEGER_CLASS_PROJECTION',EV=mid,interval=[a,b],
                n=n,halfwidth=hw,trace=trace,CDF_bias_upper=ev.outward(100*tv,True),
                proposal_precision_pass=hw<=.05,formal_precision_pass=False)
    measured=[v for v in rows.values() if v['status']=='MEASURED_INTEGER_CLASS_PROJECTION']
    return dict(seed=seed,policy_digest=archive['policy_digest'],prefix=list(source.PREFIX),
                archive_blob_sha=source.PINS[seed][1],prepared_classes=len(cells),rows=rows,
                evaluated_classes=len(measured),total_samples=sum(v['n'] for v in measured),
                proposal_precision_cells=sum(v['proposal_precision_pass'] for v in measured),
                family_delta=float(delta*338),setup_seconds=setup,formal_precision_cells=0,formal_pass=False,
                scope='independent v2 family; fixed archived suit-symmetric terminal-call projection only')
