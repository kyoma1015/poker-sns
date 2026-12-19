import os,random,unittest
from gto.qualification import passive_envelope as envelope
from gto.qualification.build import load
from gto.qualification.native_mccfr import betting
from gto.qualification.policy import act
from gto.qualification.multiplayer_joint import clone_native
from gto.native.training import NativeGame


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class FullLegalFrontierOracle(unittest.TestCase):
    def test_all_native_legal_deviations_and_short_allin_respect_local_bound(self):
        rules,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([100,100]);rng=random.Random(17183501);short=False
        for remaining in (1,2,4):
            b=betting(rules);opening=102-remaining;act(b,opening);act(b,1);bound=envelope.certify(b);self.assertEqual(bound['conditional_native_sum_gain_upper_bb'],remaining/2)
            for trial in range(9):
                deck=rng.sample(range(52),52)
                if trial==8:
                    prefix=[0,1,4,5,32,36,40,44,48];deck=prefix+[c for c in range(52) if c not in prefix]
                s=native.NativeState(game)
                for c in deck[:4]:s.apply_action(c)
                s.apply_action(opening);s.apply_action(1)
                while s.is_chance_node():s.apply_action(deck[4+len(s.audit()['board'])])
                def walk(state,owner=None):
                    nonlocal short
                    while state.is_chance_node() and not state.is_terminal():state.apply_action(deck[4+len(state.audit()['board'])])
                    if state.is_terminal():return [x/2 for x in state.returns()]
                    actions=state.legal_actions();short=short or 3 in actions
                    chosen=actions if owner==state.current_player() else [1]
                    values=[]
                    for action in chosen:
                        child=clone_native(native,game,deck,state);child.apply_action(action);values.append(walk(child,owner))
                    return max(values,key=lambda v:v[owner]) if owner is not None and len(values)>1 else values[0]
                base=walk(clone_native(native,game,deck,s));gains=[]
                for owner in (0,1):gains.append(walk(clone_native(native,game,deck,s),owner)[owner]-base[owner])
                for gain in gains:self.assertLessEqual(gain,remaining/2)
                self.assertLessEqual(sum(gains),remaining/2)
                if trial==8:self.assertEqual(sum(gains),0)
                self.assertIsNone(bound['full_root_native_BR_upper'])
        self.assertTrue(short)

    def test_reject_unmatched_and_non_postflop_frontiers(self):
        rules,_=load(os.environ['QUALIFICATION_BUILD']);b=betting(rules)
        with self.assertRaises(ValueError):envelope.certify(b)
        act(b,101);act(b,1);act(b,3)
        with self.assertRaises(ValueError):envelope.certify(b)
