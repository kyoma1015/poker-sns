"""Pinned shared public-board evaluator with exact integer moments and TV bias.
All 1326 hero combos integrated; no approximate floating point accumulation.
Separate simultaneous confidence family. No full-policy or formal admission.
"""
import ctypes as C,hashlib,itertools,math,subprocess,tempfile,time
from pathlib import Path
from fractions import Fraction as F
import numpy as np
from gto.qualification import archived_measured_169 as source, archived_integer_ev as integer, measured_ev as ev

SCALE=2**24
RATIO=F(math.comb(52,5),math.comb(48,5))
DELTA=F(1,8000)/(2*169)
_LIB=None

def build():
    global _LIB
    if _LIB is None:
        with tempfile.TemporaryDirectory(prefix='gto-vector-int-') as tmp:
            out=Path(tmp)/'vector.so'
            subprocess.run(['c++','-std=c++17','-O3','-fno-fast-math','-ffp-contract=off','-shared','-fPIC',str(Path(__file__).with_name('integer_vector_core.cc')),'-o',str(out)],check=True)
            lib=C.CDLL(str(out))
            ip=C.POINTER(C.c_int);wp=C.POINTER(C.c_uint32);up=C.POINTER(C.c_uint64);sp=C.POINTER(C.c_int64)
            lib.integer_vector_sample.argtypes=[ip,wp,C.c_uint64,C.c_uint64,up,up]
            lib.integer_vector_sample.restype=C.c_int
            lib.integer_vector_board.argtypes=[ip,ip,wp,sp];lib.integer_vector_board.restype=C.c_int
            _LIB=lib
    return _LIB

def inputs(archive):
    from gto.abstract.model import CLASSES,classes
    groups=classes();cid=np.full((52,52),-1,dtype=np.int32)
    for i,g in enumerate(groups):
        for a,b in g:cid[a,b]=cid[b,a]=i
    if len(groups)!=169 or sum(map(len,groups))!=1326 or np.count_nonzero(cid>=0)!=2652:
        raise ValueError('all physical combos required')
    rfi=archive['contexts']['rfi'];jam=archive['contexts']['vs_3bet10p5']
    raw=integer.integer_weights(source.frequency(rfi[k],8)*source.frequency(jam[k],102) for k in CLASSES)
    top=max(raw)
    if top<=0:raise ValueError('positive target range required')
    quant=tuple((w*SCALE+top//2)//top for w in raw)
    denominators=[];bias=[]
    for group in groups:
        own=group[0];ids=[int(cid[a,b]) for a,b in itertools.combinations([c for c in range(52) if c not in own],2)]
        z=sum(raw[i] for i in ids);q=sum(quant[i] for i in ids)
        if z and not q:raise ValueError('quantization lost entire target range')
        # Exact TV between original and quantized conditional law.
        tv=F(sum(abs(raw[i]*q-quant[i]*z) for i in ids),2*z*q) if z else F(0)
        denominators.append(q*len(group));bias.append(100*tv)
    return cid,np.ascontiguousarray(quant,dtype=np.uint32),denominators,bias

def decode(limbs,signed=False):
    a=int(limbs[0])+(int(limbs[1])<<64)
    return a-2**128 if signed and a>=2**127 else a

def board(board,cid,L):
    if len(board)!=5 or any(type(c) is not int or not 0<=c<52 for c in board) or len(set(board))!=5:
        raise ValueError('five distinct board cards')
    b=(C.c_int*5)(*board);out=(C.c_int64*169)()
    rc=build().integer_vector_board(b,cid.ctypes.data_as(C.POINTER(C.c_int)),L.ctypes.data_as(C.POINTER(C.c_uint32)),out)
    if rc:raise ValueError('integer board kernel '+str(rc))
    return list(out)

def evaluate(seed,*,n,max_public_boards):
    if type(n) is not int or not 2<=n<=2**25 or type(max_public_boards) is not int or n>max_public_boards:
        raise ValueError('bounded predeclared public board budget')
    from gto.abstract.model import CLASSES
    start=time.monotonic();archive=source.load_frequency(seed)
    cid,L,den,bias=inputs(archive);sums=np.zeros((169,2),dtype=np.uint64);sq=sums.copy()
    lib=build();setup=time.monotonic()-start;tick=time.monotonic()
    rng=int.from_bytes(hashlib.sha256(f'integer-shared-board-v1:{seed}:{n}'.encode()).digest()[:8],'big')
    ptr=lambda x:x.ctypes.data_as(C.POINTER(C.c_uint64))
    rc=lib.integer_vector_sample(cid.ctypes.data_as(C.POINTER(C.c_int)),L.ctypes.data_as(C.POINTER(C.c_uint32)),n,rng,ptr(sums),ptr(sq))
    if rc:raise ValueError('integer vector kernel '+str(rc))
    seconds=time.monotonic()-tick;rows={}
    for i,label in enumerate(CLASSES):
        if not den[i]:
            rows[label]=dict(status='TRUE_ZERO_RANGE',EV=None,formal_precision_pass=False);continue
        s=decode(sums[i],True);ss=decode(sq[i]);scale=50*RATIO/den[i]
        mean=F(s,n)*scale
        var=F(n*ss-s*s,n*(n-1))*scale*scale
        if var<0 or abs(mean)>50*RATIO:raise ValueError('integer moments outside support')
        width=100*RATIO
        radius=width*ev.radius(n,var/(width*width),DELTA/2)+bias[i]
        lo=max(F(-50),mean-radius);hi=min(F(50),mean+radius)
        if lo>hi:raise ValueError('confidence set outside physical support')
        a,b=ev.outward(lo,False),ev.outward(hi,True);mid=a+(b-a)/2
        hw=math.nextafter(max(mid-a,b-mid),math.inf)
        rows[label]=dict(status='SHARED_INTEGER_PROJECTION',EV=mid,interval=[a,b],halfwidth=hw,
            sample_variance=float(var),quantization_bias_upper=ev.outward(bias[i],True),proposal_precision_pass=hw<=.05,formal_precision_pass=False)
    return dict(seed=seed,n=n,rows=rows,setup_seconds=setup,board_seconds=seconds,
        prepared_classes=169,evaluated_classes=sum(r['EV'] is not None for r in rows.values()),
        proposal_precision_cells=sum(r.get('proposal_precision_pass',False) for r in rows.values()),
        formal_precision_cells=0,formal_pass=False,policy_digest=archive['policy_digest'],
        scope='shared public-board integer moment confidence family; archived class projection only')
