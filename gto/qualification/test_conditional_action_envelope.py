"""Independent exact fold envelope, residual sampling and native response tests."""
import json,os,random,unittest
from fractions import Fraction as F
from gto.qualification import fixed_action_ev as a

class FoldPressure:
    def row(self,o,average=False):
        if 0 in o.actions:return [F(1023,1024) if k==0 else F(1,1024) if k==1 else F(0) for k in o.actions]
        return [F(int(k==1)) for k in o.actions]

class Envelope(unittest.TestCase):
    def test_exact_mass_matches_brute_force_for_every_class(self):
        from gto.abstract.model import CLASSES,classes
        from itertools import combinations
        groups=dict(zip(CLASSES,classes()))
        pairs=list(combinations(range(52),2));m=[F((i*37)%109,117) for i in range(len(pairs))]
        actual=a.compatible(groups,pairs,m)
        expected={k:sum((w for own in hs for pair,w in zip(pairs,m) if not set(own).intersection(pair)),F(0)) for k,hs in groups.items()}
        self.assertEqual(actual,expected)
    def test_deterministic_fold_mass_and_residual_precision(self):
        r=a.cell_interval(F(1),F(1023,1024),0)
        self.assertTrue(r['proposal_precision_pass']);self.assertFalse(r['point_estimate'])
        self.assertFalse(r['exact']);self.assertEqual(a.needed_samples(F(1,1024),4096),0)
        self.assertEqual(a.cell_interval(F(1),F(1),0)['interval'],[1.,1.])
        self.assertEqual(a.cell_interval(None,F(0),0)['interval'],[-50.,50.])
        self.assertIsNone(a.needed_samples(F(1),4096))
        n=a.needed_samples(F(1,250),4096)
        self.assertIsNotNone(n);self.assertGreaterEqual(n,2)
        r=a.cell_interval(F(1),F(249,250),n,total=2*n,squares=4*n)
        self.assertTrue(r['proposal_precision_pass']);self.assertLessEqual(r['interval'][0],1.)
        self.assertGreaterEqual(r['interval'][1],1.)
        print('ACTION_ENVELOPE_QA='+json.dumps(dict(deterministic_halfwidth=a.cell_interval(F(1),F(1023,1024),0)['halfwidth'],residual_n=n,residual_halfwidth=r['halfwidth']),sort_keys=True),flush=True)
    def test_native_response_and_residual_law(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        g=NativeGame([100,100]);p=FoldPressure()
        deck=random.Random(9212026121117).sample(range(52),52)
        s=a.base.prepare_state(native,g,deck,());hero=s.current_player()
        action=next(x for x in s.legal_actions() if x not in (0,1,102))
        pairs=[(0,1),(2,3),(4,5)]
        profit,folds,n=a.response_table(native,g,p,(),action,hero,pairs)
        self.assertEqual(folds,(F(1023,1024),)*3);self.assertEqual(n,3)
        s.apply_action(action);s.apply_action(0)
        self.assertTrue(s.is_terminal());self.assertEqual(profit,F(int(s.returns()[hero]),2))
        value=a.residual_value(native,g,p,deck,(),action,hero,random.Random(13))
        # The independent fixed nonfold response and subsequent check/call
        # are exactly the causal fixture continuation for this deck.
        s=a.base.prepare_state(native,g,deck,(action,));s.apply_action(1)
        for _ in range(512):
            if s.is_terminal():break
            if s.is_chance_node():s.apply_action(deck[4+len(s.audit()['board'])])
            else:s.apply_action(1)
        self.assertTrue(s.is_terminal());self.assertEqual(value,int(s.returns()[hero]))
