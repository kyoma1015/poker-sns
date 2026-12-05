import unittest
from types import SimpleNamespace
from gto.qualification.fixed_attack import FixedRoot


class IndependentAttack(unittest.TestCase):
    def test_own_continuation_independent_of_candidate_private_hand_and_future(self):
        def opponent(name):return SimpleNamespace(policy_digest=name,row=lambda o,a=False:[1/len(o.actions)]*len(o.actions))
        for mode in ('call','jam'):
            a=FixedRoot(opponent('one'),100,mode);b=FixedRoot(opponent('two'),100,mode)
            self.assertEqual(a.attack_id,b.attack_id);self.assertNotEqual(a.policy_digest,b.policy_digest)
            for o in [SimpleNamespace(actor=0,round=0,history=[],actions=[0,1,100,102]),SimpleNamespace(actor=0,round=0,history=[(0,0,98),(0,1,100)],actions=[0,1]),SimpleNamespace(actor=0,round=3,history=[(0,0,98)],actions=[1,3])]:
                self.assertEqual(a.row(o),b.row(o));self.assertEqual(sum(a.row(o)),1)
    def test_no_implicit_fold_on_missing_legal_action(self):
        p=SimpleNamespace(policy_digest='test',row=lambda o,a=False:[1.])
        a=FixedRoot(p,101,'call')
        with self.assertRaises(ValueError):a.row(SimpleNamespace(actor=0,round=0,history=[],actions=[0,1,6]))
