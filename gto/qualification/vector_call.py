"""All169 terminal Call EVs by public-board/private-vector integration.

E_B[ C(52,5)/C(48,5) * sum_{hero in class,opp disjoint B,hero}
 L(opp)*(100*win-50) / (class_combos*Z_class) ] is conditional decision EV.
Card-removal and all class members are integrated BEFORE sampling public chance.
This is not continuation approximation, nonterminal action EV, or a BR bound.
"""
import ctypes as C, itertools, math, subprocess, tempfile
from pathlib import Path
import numpy as np
from gto.abstract import model
_LIB=None
RATIO=math.comb(52,5)/math.comb(48,5)


def build():
    global _LIB
    if _LIB is None:
        p=Path(tempfile.mkdtemp(prefix='vector-call-'))/'vector-call.so'
        subprocess.run(['c++','-std=c++17','-O3','-fno-fast-math','-ffp-contract=off','-shared','-fPIC',str(Path(__file__).with_name('vector_call_core.cc')),'-o',str(p)],check=True)
        _LIB=C.CDLL(str(p));_LIB.vector_call.argtypes=[model.IP,model.DP,model.DP,model.IP,C.c_uint64,C.c_uint64,model.DP,model.DP];_LIB.vector_call.restype=C.c_int
        _LIB.vector_call_board.argtypes=[model.IP,model.IP,model.DP,model.DP,model.IP,model.DP];_LIB.vector_call_board.restype=C.c_int
    return _LIB


def inputs(likelihood):
    L=np.array(likelihood,dtype=float)
    if L.shape!=(169,) or not np.all(np.isfinite(L)) or np.any(L<0) or L.max()<=0:raise ValueError('positive finite class range')
    L/=L.max();cid=np.full((52,52),-1,dtype=np.int32);classes=model.classes();combos=np.array(list(map(len,classes)),dtype=np.int32)
    for c,g in enumerate(classes):
        for a,b in g:cid[a,b]=cid[b,a]=c
    Z=np.array([sum(L[cid[a,b]] for a,b in itertools.combinations([c for c in range(52) if c not in g[0]],2)) for g in classes])
    return cid,L,Z,combos


def sample(likelihood,n,seed,*,prepared=None):
    cid,L,Z,combos=inputs(likelihood) if prepared is None else prepared
    if prepared is not None:
        expected=np.asarray(likelihood,dtype=float);expected=expected/expected.max()
        if not np.array_equal(expected,L):raise ValueError('cached range identity')
    mean=np.zeros(169);var=mean.copy();ptr=lambda x:x.ctypes.data_as(model.DP)
    rc=build().vector_call(cid.ctypes.data_as(model.IP),ptr(L),ptr(Z),combos.ctypes.data_as(model.IP),n,seed,ptr(mean),ptr(var))
    if rc:raise ValueError('vector Call kernel '+str(rc))
    return mean,var,Z


def intervals(mean,variance,n,delta):
    if n<2 or not 0<delta<1:raise ValueError('fixed-n interval')
    # Empirical Bernstein bounded payoff. Both range and sampling design are
    # fixed BEFORE the data; callers allocate delta across all cells/stages.
    width=100*RATIO;log=math.log(2/delta)
    radius=np.sqrt(2*np.maximum(0,variance)*log/n)+7*width*log/(3*(n-1))+1e-4
    return np.maximum(-50,mean-radius),np.minimum(50,mean+radius),radius
