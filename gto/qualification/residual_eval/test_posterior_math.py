import os,unittest
from fractions import Fraction as F
from gto.qualification.build import load
from gto.native.training import NativeGame
from gto.qualification.residual_eval.posterior_math import evaluate,request

class Selective:
    policy_digest='a'*64
    def row(self,o,average=False):
        p=1
        if o.round==0:
            p=int(min(o.own)>=48) if o.actor==0 else int(tuple(o.own) in ((0,1),(44,45)))
        other=0 if 0 in o.actions else max(o.actions)
        return [F(p) if a==1 else F(1-p) if a==other else F(0) for a in o.actions]

def plan(kind='ev',labels=('AA','KK')):
    return dict(schema='posterior-math-v1',public_prefix=[1]*6,public_board=[8,21,30,39,40],hero=0,labels=list(labels),kind=kind,
        forced_action_ordinal=None,limits=dict(seconds=10,max_policy_rows=30000,max_worlds=16384,max_nodes=200000))

class ActualPosteriorPath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):_,cls.native=load(os.environ['QUALIFICATION_BUILD'])
    def run_model(self,p=None,value=None,game=None,verify=lambda:True):
        p=p or Selective();return evaluate(self.native,game or NativeGame([4,4]),p,value or plan(),expected_digest=p.policy_digest,verify_unchanged=verify)
    def test_unrestricted_native_posterior_reaches_exact_ev_and_br_without_fixture_law(self):
        r=self.run_model(value=plan('both'))
        self.assertEqual(r['posterior']['identity']['private_scope'],'all board-compatible hands')
        self.assertEqual(r['posterior']['positive_hands'],[6,2])
        a=r['rows']['AA'];self.assertEqual(a['EV']['status'],'EXACT_COMPLETE');self.assertEqual(a['EV']['EV'],'1')
        self.assertEqual(a['BR']['status'],'COMPLETE_CONDITIONAL_NATIVE_BOUND');self.assertEqual(a['BR']['worlds'],12)
        self.assertEqual(r['rows']['KK']['status'],'ZERO_ACTUAL_REACH');self.assertIsNone(r['rows']['KK']['EV'])
        self.assertTrue(r['parent_array_rng_verified']);self.assertFalse(r['ordinary_registry_admission'])
    def test_forced_action_is_intervention_not_false_zero_reach(self):
        v=plan(labels=('KK',));v['forced_action_ordinal']=0;v['limits']['max_worlds']=1
        r=self.run_model(value=v)
        self.assertNotEqual(r['rows']['KK']['status'],'ZERO_ACTUAL_REACH')
        self.assertIsNone(r['rows']['KK']['EV']['EV']);self.assertGreater(F(r['rows']['KK']['EV']['residual_mass']),0)
        bad=plan();bad['forced_action_ordinal']=1
        with self.assertRaises(ValueError):self.run_model(value=bad)
    def test_request_and_exit_witness_fail_closed(self):
        with self.assertRaises(ValueError):request(dict(plan(),unexpected=True))
        with self.assertRaises(ValueError):self.run_model(verify=lambda:False)
        calls=[]
        def final_false():calls.append(1);return len(calls)==1
        with self.assertRaises(ValueError):self.run_model(value=plan(labels=('AA',)),verify=final_false)
