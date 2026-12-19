"""A sampled profile return can exceed a conditional expected BR upper."""
import unittest
from fractions import Fraction as F
from unittest.mock import patch
from types import SimpleNamespace
from gto.qualification import best_first_native_br as best,frozen_native_br as depth

class ConditionalExpectation(unittest.TestCase):
    def exercise(self,mod,kwargs):
        # A legal toy opponent chooses +2 or -2 with equal probability;
        # no unilateral choice changes this payoff, so BR expectation is 0.
        # The realized tape +2 exceeds the BR upper 0, legitimately.
        profile=SimpleNamespace(policy_digest='frozen-test-expectation')
        with patch.object(depth,'support',return_value=(F(-2),F(2),2)), \
             patch.object(mod,'upper_deal',return_value=(F(0),F(0),{})), \
             patch.object(depth,'baseline_deal',side_effect=[F(2),F(-2)]*64):
            r=mod.evaluate(None,None,profile,expected_digest=profile.policy_digest,owner=0,n=128,seed=20261211,delta=.01,**kwargs)
        self.assertGreaterEqual(r['gain_upper'],0.)
        self.assertLess(r['gain_upper'],4.)
        self.assertFalse(r['formal_pass'])
        self.assertIsNone(r['full_native_BR_upper'])
        # Truly impossible realized return must still fail closed.
        with patch.object(depth,'support',return_value=(F(-2),F(2),2)), \
             patch.object(mod,'upper_deal',return_value=(F(0),F(0),{})), \
             patch.object(depth,'baseline_deal',return_value=F(3)):
            with self.assertRaisesRegex(ValueError,'physical sample support'):
                mod.evaluate(None,None,profile,expected_digest=profile.policy_digest,owner=0,n=2,seed=1,**kwargs)
    def test_best_first(self):
        self.exercise(best,dict(max_expansions=1,max_edges=1))
    def test_depth_limited(self):
        self.exercise(depth,dict(depth=1,max_nodes=1))
