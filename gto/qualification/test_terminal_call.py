import os,unittest
import numpy as np
from gto.qualification import terminal_call
from gto.qualification.build import load
from gto.qualification.public_response import observe
from gto.qualification.native_mccfr import betting
from gto.qualification.policy import act
from gto.abstract import model
@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class Call(unittest.TestCase):
 def test_noninvariant_range_rejected(self):
  rules,_=load(os.environ['QUALIFICATION_BUILD'])
  class P:
   def row(self,o,average):
    selfcheck=len(o.own)==2 and not o.board
    if not selfcheck:raise ValueError('only own preflop/public information')
    weights=np.ones(len(o.actions));weights[o.actions.index(102) if 102 in o.actions else 0]=1+sum(o.own)/10;return weights/weights.sum()
  with self.assertRaises(AssertionError):terminal_call.tables(P(),rules,[8,102])
 def test_uniform_legal_prior_counterfactual_likelihood(self):
  rules,_=load(os.environ['QUALIFICATION_BUILD'])
  class P:
   def row(self,o,average):return [1/len(o.actions)]*len(o.actions)
  p=P();b,hero,L,C=terminal_call.tables(p,rules,[8,102]);st=betting(rules);act(st,8);expected=1/len(observe(st,(0,1),[]).actions);np.testing.assert_allclose(L,expected);self.assertTrue(np.all(L>0));np.testing.assert_array_equal(C,1)
  with self.assertRaises(ValueError):terminal_call.tables(p,rules,[8,23])
 def test_vs_fourbet_jam_counts_only_opponent_actions(self):
  rules,_=load(os.environ['QUALIFICATION_BUILD'])
  class P:
   def row(self,o,average):return [1/len(o.actions)]*len(o.actions)
  p=P();b,hero,L,C=terminal_call.tables(p,rules,[8,23,102]);self.assertEqual(hero,1);self.assertEqual(b.live[hero]/2,10.5)
  st=betting(rules);a=1/len(observe(st,(0,1),[]).actions);act(st,8);act(st,23);a*=1/len(observe(st,(0,1),[]).actions);np.testing.assert_allclose(L,a);np.testing.assert_array_equal(C,1)
