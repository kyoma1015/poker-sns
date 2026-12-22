import math,os,unittest
from fractions import Fraction as F
from gto.qualification import measured_ev as ev
from gto.qualification.clairvoyant_br_upper import sample_upper
from gto.qualification.nine_capacity_report import report_all,report_state

class MeasuredMoments(unittest.TestCase):
    def test_exact_win_tie_loss_moments(self):
        self.assertEqual(ev.moments(4,1,2),(F(1,2),F(1,6)))
        self.assertEqual(ev.moments(100,0,100),(F(1,2),F(0)))
        self.assertEqual(ev.moments(4,2,0),(F(1,2),F(1,3)))
        with self.assertRaises(ValueError):ev.moments(4,3,2)
    def test_exact_cdf_grid_discrepancy(self):
        p=[F(1,3)]*3;cdf,tv=ev.proposal(p)
        edges=[F(0)]+[F(x) for x in cdf]
        self.assertEqual(tv,sum(abs(b-a-x) for a,b,x in zip(edges,edges[1:],p))/2)
        self.assertLess(tv,F(2,2**53));self.assertEqual(cdf[-1],1.)
    def test_measured_variance_tighter_same_confidence(self):
        n=2**18
        actual=ev.radius(n,F(0),F(1,4000))
        loose=ev.radius(n,F(n,4*(n-1)),F(1,4000))
        self.assertLess(actual,loose/10)
        r=ev.cell([0,1],[[5,6],[9,10]],[.3,.7],[1.,1.],0.,delta=.001,seed=120,max_power=18,
                  sampler=lambda own,pairs,cdf,n,seed,prefix:(0,n))
        self.assertEqual(r['trace'][0]['sample_variance'],0.)
        self.assertTrue(r['proposal_precision_pass']);self.assertFalse(r['formal_precision_pass'])
        self.assertLessEqual(r['interval'][0],0.);self.assertGreaterEqual(r['interval'][1],0.)
        self.assertLess(r['halfwidth'],.05)
    def test_invalid_native_inputs_before_ffi(self):
        for pairs,cdf in (([[2]], [1.]),([[0,2]],[1.]),([[2,3]], [.9]),([[2,3],[3,2]],[.5,1.])):
            with self.assertRaises(ValueError):ev.native_counts([0,1],pairs,cdf,10,1)

class CapacityAndBR(unittest.TestCase):
    def test_capacity_report_no_state_mutation(self):
        state=dict(actions={'row':(0,1)},behavior_history={'row':[(1,[.5,.5])]},t=3)
        import copy
        old=copy.deepcopy(state)
        a=report_state(state,max_infosets=40000,row_budget_bytes=10**6)
        b=report_state(state,max_infosets=40000,row_budget_bytes=1)
        self.assertEqual(state,old);self.assertTrue(a['admitted_existing_rows'])
        self.assertFalse(b['admitted_existing_rows']);self.assertEqual(a['learning_updates'],0)
    def test_clairvoyant_bound_shrinks_or_clamps(self):
        r=sample_upper([F(1)]*128,(F(-2),F(2)),.05)
        self.assertGreaterEqual(r['upper'],1.);self.assertLess(r['upper'],2.)
        self.assertEqual(sample_upper([F(2)]*128,(F(-2),F(2)),.05)['upper'],2.)
        with self.assertRaises(ValueError):sample_upper([F(3)]*2,(F(-2),F(2)),.05)

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NativeNewQA(unittest.TestCase):
    def test_measured_native_counts_royal_board(self):
        r=ev.cell([0,1],[[5,6],[9,10]],[.3,.7],[1.,1.],0.,delta=.001,seed=120,
                  max_power=18,prefix=[32,36,40,44,48])
        t=r['trace'][0]
        self.assertEqual((t['wins'],t['ties'],t['losses']),(0,2**18,0))
        self.assertEqual(t['sample_variance'],0.)
        self.assertTrue(r['proposal_precision_pass']);self.assertFalse(r['formal_precision_pass'])
        print('MEASURED_EV_QA',r['n'],r['halfwidth'],t['sample_variance'],flush=True)
    def test_actual_archive_capacity_read_only(self):
        import json
        reports=report_all()
        self.assertEqual(len(reports),4)
        self.assertEqual([x['infosets'] for x in reports],[19633,19930,19280,19804])
        for r in reports:
            self.assertTrue(r['admitted_existing_rows']);self.assertEqual(r['learning_updates'],0)
            self.assertGreater(r['remaining_accounted_bytes'],0);self.assertFalse(r['actual_next_batch_verified'])
            # Print aggregate counts only, never raw optimizer state.
            print('CAPACITY_QA',json.dumps({k:v for k,v in r.items() if k!='payload_sha256'},sort_keys=True),flush=True)
    def test_native_clairvoyant_upper_smoke(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.clairvoyant_br_upper import evaluate
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        r=evaluate(native,NativeGame([4,4]),0,{},n=8,seed=12920261211,delta=.001,max_nodes=5000,max_seconds=10)
        self.assertEqual(r['n'],8);self.assertLessEqual(r['upper'],2.)
        self.assertGreaterEqual(r['upper'],r['mean'])
        self.assertIsNone(r['full_native_BR_upper']);self.assertFalse(r['formal_pass'])
        print('BR_UPPER_QA',r['mean'],r['upper'],r['sample_variance'],flush=True)
