import os,unittest
from fractions import Fraction as F
from gto.qualification.build import load
from gto.native.training import NativeGame
from gto.qualification.public_policy_posterior import build
from gto.qualification.residual_eval.posterior_continuation import evaluate
from gto.qualification.residual_eval.posterior_math import public_events
from gto.qualification.test_public_policy_posterior import Provider

class Continuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):_,cls.native=load(os.environ['QUALIFICATION_BUILD'])
    def data(self):
        g=NativeGame([4,4]);p=Provider();board=(8,21,30,39,40);prefix=(1,)*6
        e,_,_=public_events(self.native,g,prefix,board)
        post=build(self.native,g,p,e,policy_digest=p.policy_digest,verify=lambda:True,pairs=((48,49),(0,1),(24,32)))
        return g,p,post,board,prefix
    def call(self,data,**kw):
        g,p,post,board,prefix=data
        opts=dict(hero=0,own=[(48,49)],public_prefix=prefix,public_board=board,expected_digest=p.policy_digest,verify=lambda:True,max_worlds=2,max_nodes=100,seconds=5);opts.update(kw)
        return evaluate(self.native,g,p,post,**opts)
    def test_exact_chunk_mixture_preserves_mass_support_and_variance(self):
        d=self.data();a=self.call(d,chunk_size=1);b=self.call(d,chunk_size=2)
        self.assertEqual(a['status'],'EXACT_COMPLETE');self.assertEqual(a['EV'],'0');self.assertEqual(a['EV_interval'],b['EV_interval'])
        self.assertEqual(a['residual_mass'],'0');self.assertEqual(a['exact_payoff_variance'],'1')
        self.assertEqual(a['certified_payoff_support'],['-1','1']);self.assertEqual(a['chunks'],2)
    def test_partial_private_subset_is_not_renormalized_to_full_evidence(self):
        r=self.call(self.data(),max_worlds=1,chunk_size=1)
        self.assertEqual(r['status'],'INCOMPLETE_NO_CERTIFICATE');self.assertIsNone(r['EV'])
        self.assertEqual(F(r['resolved_mass'])+F(r['residual_mass']),1);self.assertEqual(r['covered_private_mass'],'1/2')
        self.assertIsNone(r['certified_payoff_support'])
    def test_wrong_game_or_false_guard_discards_results(self):
        with self.assertRaises(ValueError):self.call(self.data(),verify=lambda:False)
        g,p,post,b,h=self.data()
        with self.assertRaises(ValueError):evaluate(self.native,NativeGame([8,8]),p,post,hero=0,own=[(48,49)],public_prefix=h,public_board=b,expected_digest=p.policy_digest,verify=lambda:True)
