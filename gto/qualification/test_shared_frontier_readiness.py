import json,os,random,unittest
from fractions import Fraction as F
import numpy as np
from gto.qualification import integer_vector_ev as v

class SharedVector(unittest.TestCase):
    def test_signed_limbs(self):
        self.assertEqual(v.decode([2**64-1,2**64-1],True),-1)
        self.assertEqual(v.decode([1,1]),2**64+1)
    def test_board_exact_against_direct_private_pair_oracle(self):
        from gto.qualification.build import load
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        from gto.abstract.model import CLASSES
        cid,L,den,bias=v.inputs(v.source.load_frequency(17120101))
        board=[0,5,10,15,20];remaining=[c for c in range(52) if c not in board]
        import itertools
        hands=[(a,b,tuple(native.rank7([a,b]+board)),int(cid[a,b])) for a,b in itertools.combinations(remaining,2)]
        result=v.board(board,cid,L)
        for label in ('AA','AQs','72o','KK'):
            i=CLASSES.index(label);expected=0
            for a,b,rank,cl in hands:
                if cl!=i:continue
                for c,d,r,op in hands:
                    if a in (c,d) or b in (c,d):continue
                    expected+=int(L[op])*((rank>r)-(rank<r))
            self.assertEqual(result[i],expected)
        self.assertTrue(all(abs(x)<=d for x,d in zip(result,den)))
        self.assertTrue(all(b>=0 for b in bias))
    def test_shared_all169_new_family(self):
        for seed in v.source.PINS:
            r=v.evaluate(seed,n=8192,max_public_boards=8192)
            self.assertEqual(r['evaluated_classes'],169);self.assertFalse(r['formal_pass'])
            rows=list(r['rows'].values())
            self.assertTrue(all(x['sample_variance']>=0 and x['interval'][0]<=x['EV']<=x['interval'][1] for x in rows))
            print('SHARED_VECTOR_QA',json.dumps(dict(seed=seed,n=r['n'],evaluated=r['evaluated_classes'],
                precision=r['proposal_precision_cells'],board_seconds=r['board_seconds'],setup_seconds=r['setup_seconds'],
                min_halfwidth=min(x['halfwidth'] for x in rows),max_halfwidth=max(x['halfwidth'] for x in rows),
                max_bias=max(x['quantization_bias_upper'] for x in rows)),sort_keys=True),flush=True)

class FrontierAndReadiness(unittest.TestCase):
    def test_hu50_all_legal_frontier(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.hu50_frontier_dp import deal,evaluate
        _,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([100,100])
        deck=random.Random(92120261211).sample(range(52),52)
        lo1,hi1,c1=deal(native,game,deck,0,depth=1,max_nodes=1000)
        lo2,hi2,c2=deal(native,game,deck,0,depth=2,max_nodes=1000)
        self.assertLessEqual(lo1,lo2);self.assertGreaterEqual(hi1,hi2)
        self.assertGreater(c2['legal_edges'],c1['legal_edges']);self.assertGreater(c2['cuts'],0)
        r=evaluate(native,game,owner=0,n=8,seed=92120261212,depth=2,max_nodes=1000)
        self.assertLessEqual(r['upper'],50.);self.assertIsNone(r['full_native_BR_upper'])
        print('HU50_FRONTIER_QA',json.dumps(r,sort_keys=True),flush=True)
    def test_archived_nine_strategy_drift(self):
        from gto.qualification.nine_convergence_readiness import report_all
        rows=report_all();self.assertEqual(len(rows),4)
        for r in rows:
            self.assertTrue(r['state_unchanged']);self.assertEqual(r['learning_updates'],0)
            self.assertFalse(r['convergence_verified']);self.assertGreaterEqual(r['common_rows'],1)
            self.assertTrue(0<=r['average_strategy_TV_mean']<=1)
            print('NINE_READINESS_QA',json.dumps(r,sort_keys=True),flush=True)
