"""Explicit local fixture oracle; no protected policy, archive, learning or network. Run as module."""
import ctypes as C,random,time,json,base64,hashlib,subprocess,tempfile,zlib
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations,product
from math import comb
from gto.qualification.residual_eval import suit_orbit_rank as o, native_rank_order as order
from gto.qualification.residual_eval.allin_integer_kernel import Prepared
lib=None

def build_rank_reference(root):
    source=Path(__file__).resolve().parents[3]/'handoff/gto/compressed/g11_rules_embed.h.zlib.b64'
    raw=zlib.decompress(base64.b64decode(source.read_text().strip(),validate=True))
    if hashlib.sha256(raw).hexdigest()!='870b64c0253be86ef139d0c2437d202d9d4f10097e871dd8bde526402dd49353':
        raise ValueError('pinned native rank source differs')
    text=raw.decode('utf-8')
    start=text.index('static V five(');end=text.index('\n}',text.index('static V rank7('))
    exact=text[start:end]
    wrapper = """#include <algorithm>
#include <array>
#include <cstdint>
#include <stdexcept>
#include <vector>
using I=int64_t; using V=std::vector<I>;
static void require(bool b,const char* s){if(!b)throw std::runtime_error(s);}
""" + exact + """
extern "C" int exact_rank7(const int* cs,int* out){
 V cards;for(int i=0;i<7;++i)cards.push_back(cs[i]);
 auto r=rank7(cards);for(size_t i=0;i<r.size();++i)out[i]=int(r[i]);return int(r.size());
}
"""
    path=Path(root)/'rank_reference.cc';path.write_text(wrapper)
    so=Path(root)/'rank_reference.so'
    subprocess.run(['c++','-O2','-std=c++20','-fno-fast-math','-ffp-contract=off','-shared','-fPIC',str(path),'-o',str(so)],check=True)
    lib=C.CDLL(str(so))
    lib.exact_rank7.argtypes=[C.POINTER(C.c_int),C.POINTER(C.c_int)]
    lib.exact_rank7.restype=C.c_int
    return lib

def rank(cs):
    if lib is None:raise ValueError("run standalone oracle explicitly")
    out=(C.c_int*16)()
    n=lib.exact_rank7((C.c_int*7)(*cs),out)
    return tuple(out[:n])
def direct(b):
    return order.order([(rank(h+b),h) for h in combinations([c for c in range(52) if c not in b],2)])
def direct_dense(board,h,p,g):
    out={k:[F(0),F(0)] for k in g}
    for k,hs in g.items():
        for x in hs:
            for y,v in p.items():
                if len(set(x+y+board))!=9:continue
                w=h.get(x,0)*v;rx,ry=rank(x+board),rank(y+board)
                out[k][0]+=w;out[k][1]+=50*w*((rx>ry)-(rx<ry))
    return tuple({k:v[i] for k,v in out.items()} for i in (0,1))

def main():
    global lib
    with tempfile.TemporaryDirectory(prefix="orbit-rank-oracle-") as directory:
        lib=build_rank_reference(directory)
        # C(52,5) colex index is independent of the candidate's rank-layout ordering.
        start=time.perf_counter()
        cover=bytearray(o.TOTAL); n=0
        cs=[[comb(c,i+1) for c in range(52)] for i in range(5)]
        for index in range(o.TOTAL):
            b=o.board_at(index)
            v=sum(cs[i][c] for i,c in enumerate(b))
            assert cover[v]==0
            cover[v]=1;n+=1
        assert all(cover) and n==o.TOTAL
        print(json.dumps({'physical_board_bijection':n,'seconds':time.perf_counter()-start}),flush=True)
        # Actual pinned native rank implementation: independent direct ranking, arbitrary
        # suit weights (not averaged), tie/blocker-safe dense sums.
        rng=random.Random(2719);rank_checks=dense_checks=0
        own={(4,8):F(2,3),(5,9):F(1,7),(48,49):F(1,11)}
        op={(6,10):F(3,5),(7,11):F(4,9),(4,8):F(1,3),(16,29):F(5,17)}
        g={'X':list(own)}
        k=Prepared(own,op,g,-50,100);assert not o.invariant(k)
        for index in rng.sample(range(o.TOTAL),12):
            s=o.RankStream(rank,lambda:True)
            hs,rs,_=s.block(index,1)
            expected=dict(zip(*direct(o.board_at(index))))
            assert all(expected[h]==r for h,r in zip(hs,rs));rank_checks+=len(hs)
            assert k.evaluate(hs,rs)==direct_dense(o.board_at(index),own,op,g);dense_checks+=1
        # Benchmark same complete 24-member orbit, identical physical boards and laws.
        i=100000
        while True:
            rep,p,left,origin=o.locate(i)
            if left==24:break
            i+=left
        assert left==24
        sym_h={tuple(x):F(2,7) for x in combinations(range(48,52),2)}
        sym_p={(40+a,44+b):F(3,11) for a,b in product(range(4),repeat=2)}
        sym_g={'AA':list(sym_h)};symmetric=Prepared(sym_h,sym_p,sym_g,-50,100)
        assert o.invariant(symmetric)
        def bench(kernel,collapse):
            begin=time.perf_counter();s=o.RankStream(rank,lambda:True);count=0;loops=0;total=None
            while count<24:
                hs,rs,t=s.block(i+count,24-count,collapse=collapse)
                m,v=kernel.evaluate(hs,rs)
                if total is None:total=[{k:F(0) for k in m},{k:F(0) for k in v}]
                for j,z in enumerate((m,v)):
                    for key,value in z.items():total[j][key]+=value*t
                count+=t;loops+=1
            return total,time.perf_counter()-begin,s.native_rank_calls,loops
        def baseline(kernel):
            begin=time.perf_counter();total=None
            for j in range(i,i+24):
                m,v=kernel.evaluate(*direct(o.board_at(j)))
                if total is None:total=[{k:F(0) for k in m},{k:F(0) for k in v}]
                for p,z in enumerate((m,v)):
                    for key,value in z.items():total[p][key]+=value
            return total,time.perf_counter()-begin
        results={}
        for name,kernel,collapse in [('asymmetric',k,False),('symmetric',symmetric,True)]:
            old,t0=baseline(kernel);new,t1,calls,loops=bench(kernel,collapse)
            assert old==new
            results[name]={'baseline_seconds':t0,'orbit_seconds':t1,'ratio':t0/t1,'native_rank_calls_before':24*1081,'after':calls,'kernel_calls_before':24,'after_kernel_calls':loops,'exact_mass_and_ev_match':True}
        print(json.dumps({'native_rank_vectors_equal_entries':rank_checks,'dense_exact_board_sums':dense_checks,'representative_24_orbit_start':i,'benchmarks':results}),flush=True)

if __name__=="__main__":main()
