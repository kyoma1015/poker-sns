"""Fixed-n measured HU50 terminal-call projection on pinned archives.

No adaptive stopping or repeated looks. Each selected class gets a disjoint
deterministic simulation stream and an explicit per-cell confidence allocation.
This is a new evaluation family, not a certificate for the full native policy.
"""
from fractions import Fraction as F
import hashlib,math
from gto.qualification import archived_measured_169 as source, archived_integer_ev as integer, measured_ev as ev

# Predeclared fresh classes; excludes all cells evaluated by v1 and v2.
EXCLUDED=frozenset(('AA','AKo','72o','JJ','AQs','T9s'))
N=2**25
FAMILY_DELTA=F(1,8000)
CELL_DELTA=FAMILY_DELTA/(2*169)

def evaluate(seed,*,labels,max_total_samples):
    from gto.abstract.model import CLASSES
    labels=tuple(labels)
    if (not labels or len(set(labels))!=len(labels) or not set(labels)<=set(CLASSES)
        or set(labels)&EXCLUDED):
        raise ValueError('unique fresh fixed-n class labels required')
    if type(max_total_samples) is not int or len(labels)*N>max_total_samples:
        raise ValueError('fixed-n sample budget exceeded')
    archive=source.load_frequency(seed);cells=integer.prepare(archive)
    rows={label:dict(status='TRUE_ZERO_RANGE' if cell is None else 'NOT_EVALUATED',EV=None,
                       formal_precision_pass=False) for label,cell in cells.items()}
    for label in labels:
        if cells[label] is None:continue
        own,pairs,masses=cells[label];cdf,tv=integer.grid(masses)
        s=int.from_bytes(hashlib.sha256(f'archived-fixed-v3:{seed}:{label}'.encode()).digest()[:8],'big')
        wins,ties=ev.native_counts(own,pairs,cdf,N,s)
        mean,var=ev.moments(N,wins,ties)
        # EB and Hoeffding each receive half the cell budget; no dyadic
        # penalty because the sample count and labels precede all outcomes.
        radius=100*(ev.radius(N,var,CELL_DELTA/2)+tv)
        value=100*mean-50
        a=ev.outward(max(F(-50),value-radius),False)
        b=ev.outward(min(F(50),value+radius),True)
        mid=a+(b-a)/2;hw=math.nextafter(max(mid-a,b-mid),math.inf)
        rows[label]=dict(status='FIXED_N_CLASS_PROJECTION',EV=mid,interval=[a,b],
             n=N,halfwidth=hw,sample_variance=float(var),CDF_bias_upper=ev.outward(100*tv,True),
             proposal_precision_pass=hw<=.05,formal_precision_pass=False)
    done=[r for r in rows.values() if r['status']=='FIXED_N_CLASS_PROJECTION']
    return dict(seed=seed,archive_blob_sha=source.PINS[seed][1],policy_digest=archive['policy_digest'],
                prefix=list(source.PREFIX),rows=rows,prepared_classes=len(cells),evaluated_classes=len(done),
                total_samples=sum(r['n'] for r in done),proposal_precision_cells=sum(r['proposal_precision_pass'] for r in done),
                fixed_n=N,cell_delta=float(CELL_DELTA),family_delta=float(FAMILY_DELTA),formal_precision_cells=0,
                formal_pass=False,scope='independent fixed-n class projection; no all-action or full-policy proof')
