"""Read-only measured terminal-call EV from pinned archived class frequencies.

The archive contains representative class rows, NOT a proof of suit invariance
of the original full policy. We explicitly evaluate the suit-symmetric class
projection on HU50 zero-rake, zero-ante prefix [8,23,102]. No training, strategy
publication, or formal precision claim. Separate confidence family.
"""
from fractions import Fraction as F
import gzip,hashlib,io,itertools,json,math
from pathlib import Path
from gto.qualification import measured_ev as ev

PINS={
 17120101:(40140,'13b6a471ac9fe4ed7d2601b4f52594bf57913189','906e838eee7b8d8343cfa658d195348b4e6ea330a22aa3efa1932edad224a0bc'),
 17120102:(40077,'eace4e8c9c6b7e7a58d6fc73cc3d2111bab00bbb','e084de91d2d26aa827d8433b531815c282eb5afbf516e31cde962ea97a8a9bf8'),
}
ROOT=Path('docs/qa/br-adaptive-20261128')
PREFIX=(8,23,102)

def load_frequency(seed,root=ROOT):
    size,blob,pid=PINS[seed]
    path=Path(root)/str(seed)/'warm/EV/169-frequencies-final.json.gz'
    with path.open('rb') as f:raw=f.read(size+1)
    if len(raw)!=size or hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=blob:
        raise ValueError('pinned archived frequency blob mismatch')
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:data=stream.read(8*1024**2+1)
    if len(data)>8*1024**2:raise ValueError('frequency decode budget')
    result=json.loads(data)
    if result['policy_digest']!=pid:raise ValueError('archived policy identity mismatch')
    return result

def frequency(row,action):
    a=row['actions'];p=row['frequency']
    if (len(a)!=len(p) or not a or any(type(x) is not int for x in a) or len(set(a))!=len(a)
        or action not in a or any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=1 for x in p)
        or abs(math.fsum(p)-1)>1e-12):
        raise ValueError('explicit normalized archived action row required')
    q=[F(x) for x in p];return q[a.index(action)]/sum(q)

def prepare(archive):
    from gto.abstract.model import CLASSES,classes
    groups={label:tuple(tuple(sorted(h)) for h in g) for label,g in zip(CLASSES,classes())}
    combos={h:label for label,g in groups.items() for h in g}
    if len(groups)!=169 or sum(map(len,groups.values()))!=1326 or set(combos)!=set(itertools.combinations(range(52),2)):
        raise ValueError('all 1326 distinct physical hand combos required')
    contexts=archive['contexts'];rfi=contexts['rfi'];jam=contexts['vs_3bet10p5']
    if set(rfi)!=set(groups) or set(jam)!=set(groups):
        raise ValueError('all169 source rows required')
    likelihood={k:frequency(rfi[k],8)*frequency(jam[k],102) for k in groups}
    cells={}
    for label,group in groups.items():
        own=group[0];pairs=list(itertools.combinations([c for c in range(52) if c not in own],2))
        masses=[likelihood[combos[p]] for p in pairs];z=sum(masses)
        if len(pairs)!=1225:raise ValueError('physical card removal failed')
        if not z:
            cells[label]=None
            continue
        target=[m/z for m in masses];weights=[float(x) for x in target]
        rational=[F(x) for x in weights];s=sum(rational)
        if not s:raise ValueError('rounded range lost all mass')
        # Account for binary64 bridge to measured_ev.cell, in addition to its
        # exact quantized sampling-law TV calculation.
        bridge_tv=sum(abs(a-b/s) for a,b in zip(target,rational))/2
        cells[label]=(own,pairs,weights,bridge_tv)
    return cells

def evaluate(seed,*,labels,max_power,max_total_samples,family_delta=.000125,sampler=None,archive=None):
    if (type(max_power) is not int or not 18<=max_power<=25 or type(max_total_samples) is not int
        or max_total_samples<1 or not 0<family_delta<=.000125):
        raise ValueError('explicit bounded independent evaluation family')
    data=load_frequency(seed) if archive is None else archive
    if data['policy_digest']!=PINS[seed][2]:raise ValueError('pinned policy digest')
    cells=prepare(data)
    labels=tuple(labels)
    if not labels or len(set(labels))!=len(labels) or not set(labels)<=set(cells):
        raise ValueError('unique predeclared class labels')
    if len(labels)*2**max_power>max_total_samples:
        raise ValueError('worst-case family sample budget exceeded')
    delta=math.nextafter(family_delta/(2*169),0.)
    rows={label:dict(status='NOT_EVALUATED',EV=None,formal_precision_pass=False) for label in cells}
    for label in cells:
        if cells[label] is None:rows[label]=dict(status='TRUE_ZERO_RANGE',EV=None,formal_precision_pass=False)
    used=0
    for label in labels:
        if cells[label] is None:continue
        own,pairs,weights,tv=cells[label]
        cell_seed=int.from_bytes(hashlib.sha256(f'archived-measured-v1:{seed}:{label}'.encode()).digest()[:8],'big')
        r=ev.cell(own,pairs,weights,[1.]*len(pairs),50.,delta=delta,seed=cell_seed,max_power=max_power,sampler=sampler)
        lo,hi=r['interval'];lo=ev.outward(max(F(-50),F(lo)-100*tv),False);hi=ev.outward(min(F(50),F(hi)+100*tv),True)
        mid=lo+(hi-lo)/2;hw=math.nextafter(max(mid-lo,hi-mid),math.inf)
        used+=r['n']
        rows[label]=dict(status='MEASURED_CLASS_PROJECTION',EV=mid,interval=[lo,hi],halfwidth=hw,n=r['n'],
            sample_variance=r['trace'][-1]['sample_variance'],bridge_bias_upper=ev.outward(100*tv,True),
            proposal_precision_pass=hw<=.05,formal_precision_pass=False)
    return dict(seed=seed,policy_digest=data['policy_digest'],prefix=list(PREFIX),rows=rows,
                prepared_classes=len(cells),selected_classes=len(labels),total_samples=used,cell_delta=delta,
                evaluated_classes=sum(r['status']=='MEASURED_CLASS_PROJECTION' for r in rows.values()),
                proposal_precision_cells=sum(r.get('proposal_precision_pass',False) for r in rows.values()),
                formal_precision_cells=0,formal_pass=False,
                scope='archived class-symmetric projected HU50 terminal-call range; not full policy suit-invariance or all-action precision')
