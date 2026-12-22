import os,unittest
from gto.qualification.build import load
from gto.native.training import NativeGame
from gto.qualification.multiplayer_joint import SparseJoint,Joint,expanded_decks
from gto.qualification.multiplayer_eval_contract import sparse_finite_oracle

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native required')
class Bridge(unittest.TestCase):
 @classmethod
 def setUpClass(cls):_,cls.native=load(os.environ['QUALIFICATION_BUILD'])
 def test_native_three_all_seat_br_without_sampling_or_learning(self):
  for rules in ({},{'bba':2,'rake_num':1,'rake_den':10}):
   g=NativeGame([8,6,4],**rules);s=SparseJoint(self.native,g,average_mode='lazy')
   q=Joint(self.native,g,expanded_decks(3),[.25]*4,action_scope='preflop',max_nodes=5000)
   before=s.state()['digest'];r=sparse_finite_oracle(s,q,verify_unchanged=lambda:None)
   for p in range(3):self.assertAlmostEqual(r['finite_BR_bb'][p],q.br(q.policy(),p),places=12)
   self.assertEqual(before,s.state()['digest']);self.assertEqual(s.t,0)
   self.assertEqual(r['sparse_rows_after'],0);self.assertIsNone(r['full_native_BR_upper'])
 def test_incompatible_action_tree_and_profile_fail_closed(self):
  g=NativeGame([8,6,4]);s=SparseJoint(self.native,g,average_mode='lazy')
  q=Joint(self.native,g,expanded_decks(3),[.25]*4,action_scope='allin',max_nodes=5000)
  with self.assertRaises(ValueError):sparse_finite_oracle(s,q,verify_unchanged=lambda:None)
  s.game=NativeGame([10,6,4])
  with self.assertRaises(ValueError):sparse_finite_oracle(s,q,verify_unchanged=lambda:None)

 def test_verifier_false_and_changed_sparse_state_are_rejected(self):
  g=NativeGame([8,6,4]);s=SparseJoint(self.native,g,average_mode='lazy')
  q=Joint(self.native,g,expanded_decks(3),[.25]*4,action_scope='preflop',max_nodes=5000)
  with self.assertRaises(ValueError):sparse_finite_oracle(s,q,verify_unchanged=lambda:False)
  calls=[]
  def changed():
   calls.append(1)
   if len(calls)==2:s.rng.random()
  with self.assertRaises(ValueError):sparse_finite_oracle(s,q,verify_unchanged=changed)
  calls=[]
  def end_false():
   calls.append(1);return len(calls)<3
  with self.assertRaises(ValueError):sparse_finite_oracle(s,q,verify_unchanged=end_false)
