import time,unittest
from types import SimpleNamespace
from unittest.mock import patch
from . import posterior_process as p
from .test_posterior_math import plan

class Boundary(unittest.TestCase):
    def invoke(self,fn,verify=lambda:True,seconds=2):
        request=plan();request['limits']['seconds']=seconds
        with patch.object(p.posterior_math,'evaluate',side_effect=fn):
            return p.hard_evaluate(SimpleNamespace(__file__=__file__),None,SimpleNamespace(policy_digest='d'),request,expected_digest='d',verify_unchanged=verify)
    def test_completed_and_resource_refusal(self):
        def good(*a,**k):return dict(policy_digest='d',parent_array_rng_verified=True)
        r=self.invoke(good);self.assertEqual(r['status'],'COMPLETED');self.assertLessEqual(r['AS_limit_bytes'],p.MAX_AS)
        with patch.object(p.transport,'resource_guard',side_effect=MemoryError('reserve')):
            with self.assertRaises(MemoryError):self.invoke(good)
    def test_child_mutation_and_failure_discard(self):
        state=[True]
        def bad(*a,**k):state[0]=False;return dict(policy_digest='d',parent_array_rng_verified=True)
        with self.assertRaisesRegex(ValueError,'partial results discarded'):self.invoke(bad,lambda:state[0])
        self.assertTrue(state[0]) # parent cannot observe child copy-on-write mutation
        with self.assertRaises(ValueError):self.invoke(lambda *a,**k:1/0)
    def test_absolute_worker_timeout(self):
        def stuck(*a,**k):
            while True:time.sleep(.01)
        start=time.monotonic()
        with self.assertRaises(TimeoutError):self.invoke(stuck,seconds=.3)
        self.assertLess(time.monotonic()-start,.8)
    def test_native_posterior_and_conditional_br_cross_process(self):
        import os
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from .test_posterior_math import Selective
        _,native=load(os.environ['QUALIFICATION_BUILD']);policy=Selective()
        r=p.hard_evaluate(native,NativeGame([4,4]),policy,plan('both',labels=('AA',)),expected_digest=policy.policy_digest,verify_unchanged=lambda:True)
        self.assertEqual(r['report']['rows']['AA']['EV']['EV'],'1')
        self.assertEqual(r['report']['rows']['AA']['BR']['status'],'COMPLETE_CONDITIONAL_NATIVE_BOUND')
        self.assertTrue(r['parent_array_rng_source_native_verified'])
        self.assertIsNone(r['report']['full_native_BR_upper'])
