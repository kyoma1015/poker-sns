import ctypes as C, itertools, unittest
import numpy as np
from gto.abstract import model
from gto.qualification import vector_call as v, public_chance_solver as pcs


class VectorCallOracle(unittest.TestCase):
    def test_board_integral_matches_independent_pair_enumeration(self):
        L=np.zeros(169);L[model.CLASSES.index('KK')]=1;cid,L,Z,combos=v.inputs(L)
        board=[0,5,10,15,20];out=np.zeros(169);ptr=lambda x:x.ctypes.data_as(model.DP)
        lib=v.build();rc=lib.vector_call_board(model.ints(board),cid.ctypes.data_as(model.IP),ptr(L),ptr(Z),combos.ctypes.data_as(model.IP),ptr(out));self.assertEqual(rc,0)
        # Independent native-style seven-card evaluator is reused for ranks,
        # but pair enumeration does NOT use rank-prefix/card-marginal summation.
        from gto.qualification import fullstreet_solver as fs
        # pcs_world exported by the same frozen native rank engine.
        lib.pcs_world.argtypes=[model.IP]*4;lib.pcs_world.restype=C.c_int
        holes=np.empty((1081,2),np.int32);codes=np.zeros(1081,np.int32);ranks=codes.copy()
        self.assertEqual(lib.pcs_world(model.ints(board),holes.ctypes.data_as(model.IP),codes.ctypes.data_as(model.IP),ranks.ctypes.data_as(model.IP)),1081)
        for label in ('AA','KK','QQ','AKs','32o'):
            c=model.CLASSES.index(label);total=0.
            for i,(a,b) in enumerate(holes):
                if cid[a,b]!=c:continue
                for j,(x,y) in enumerate(holes):
                    if L[cid[x,y]] and len({int(a),int(b),int(x),int(y)})==4:
                        win=float(ranks[i]>ranks[j])+.5*float(ranks[i]==ranks[j]);total+=L[cid[x,y]]*(100*win-50)
            self.assertAlmostEqual(out[c],v.RATIO*total/(combos[c]*Z[c]),places=10)

    def test_change_of_measure_counts_small_deck_exactly(self):
        # Independent combinatorial identity with two hidden hands and a board.
        D=9;K=3;hero={0,1};opps=list(itertools.combinations(range(2,D),2));boards=list(itertools.combinations(range(D),K))
        direct=sum((sum(o)%3-1) for o in opps)/len(opps)
        import math
        factor=math.comb(D,K)/math.comb(D-4,K)
        vector=sum(sum((sum(o)%3-1) for o in opps if not (hero|set(o))&set(b)) for b in boards)*factor/(len(boards)*len(opps))
        self.assertAlmostEqual(direct,vector,places=14)

    def test_finite_bounds_and_true_zero_range(self):
        L=np.ones(169);mean,var,Z=v.sample(L,64,17182001);self.assertTrue(np.all(np.abs(mean)<=50*v.RATIO+1e-8));self.assertTrue(np.all(var>=0));self.assertTrue(np.all(Z==1225))
        lo,hi,r=v.intervals(mean,var,64,1e-6);self.assertTrue(np.all(lo<=hi));self.assertTrue(np.all(r>0))
        m2,v2,z2=v.sample(L,64,17182001,prepared=v.inputs(L));np.testing.assert_array_equal(mean,m2);np.testing.assert_array_equal(var,v2)
        with self.assertRaises(ValueError):v.sample(np.arange(169.),64,17,prepared=v.inputs(L))
