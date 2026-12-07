import unittest
from types import SimpleNamespace
from gto.qualification.fixed_attack import FixedRoot,FrozenSeat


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

    def test_full_owner_continuation_frozen_across_candidate_changes(self):
        attacker=SimpleNamespace(row=lambda o,a=False:[0.,1.])
        one=SimpleNamespace(policy_digest='one',row=lambda o,a=False:[1.,0.])
        two=SimpleNamespace(policy_digest='two',row=lambda o,a=False:[.25,.75])
        for owner in (0,1):
            a=FrozenSeat(one,attacker,owner,'a'*64);b=FrozenSeat(two,attacker,owner,'a'*64)
            self.assertEqual(a.attack_id,b.attack_id)
            self.assertNotEqual(a.policy_digest,b.policy_digest)
            for street in range(4):
                own=SimpleNamespace(actor=owner,round=street,actions=[0,1])
                opp=SimpleNamespace(actor=1-owner,round=street,actions=[0,1])
                self.assertEqual(a.row(own),b.row(own))
                self.assertNotEqual(a.row(opp),b.row(opp))
