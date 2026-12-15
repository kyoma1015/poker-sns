"""Independent native fixtures: chance removal and all legal policy actions."""
import os
import unittest
from fractions import Fraction as F
from types import SimpleNamespace as S
from gto.native.training import NativeGame
from gto.qualification.build import load
from . import native_continuation_tree as n, continuation_tree as t, residual_rollout as old


class NativeContinuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,cls.native=load(os.environ.get('QUALIFICATION_BUILD','/tmp/native-qualification'))

    def law(self,policy,game=None):
        game=game or NativeGame([100,100]);own=(0,1);op=(2,3)
        m=S(residual=F(1),mass={0:F(1)},pairs=(op,),leaves={0:({own:F(1)},(F(1),),{own:F(1)},(8,1))})
        p=S(mixture=m,hero=0,support=(F(-50),F(50)))
        return n.NativeLaw(self.native,game,policy,p,lambda:True)

    def test_exact_river_expectation_matches_independent_native_replay(self):
        class CheckCall:
            def row(self,o,average=False):return [F(int(a==1)) for a in o.actions]
        law=self.law(CheckCall());node=n.Position(0,(0,1),(2,3))
        s=old.base.prepare_state(self.native,law.game,(0,1,2,3),(8,1))
        hist=[];board=(4,5,6,7)
        while len(s.audit()['board'])<4 or not s.is_chance_node():
            self.assertFalse(s.is_terminal())
            if s.is_chance_node():
                a=board[len(s.audit()['board'])];hist.append(('chance',a))
            else:a=1;hist.append(('action',a))
            s.apply_action(a)
        node=n.Position(0,(0,1),(2,3),tuple(hist))
        row=law.expand(node);self.assertEqual(len(row),44)
        self.assertEqual(sum(p for p,_ in row),1)
        direct=[]
        for c in range(8,52):
            s=old.base.prepare_state(self.native,law.game,(0,1,2,3),(8,1))
            for _,a in hist:s.apply_action(a)
            s.apply_action(c)
            while not s.is_terminal():s.apply_action(1)
            direct.append(F(int(s.returns()[0]),2))
        r=t.enclose(node,law.expand,support=law.support,max_nodes=500)
        self.assertEqual(r['interval'],(sum(direct)/44,)*2)
        self.assertEqual(r['unresolved'],0)

    def test_forced_turn_runout_matches_native_settlement(self):
        law=self.law(None)
        private=(0,1,2,3);prefix=(8,1)
        s=old.base.prepare_state(self.native,law.game,private,prefix)
        hist=[];board=(4,5,6,7)
        while len(s.audit()['board'])<4:
            self.assertFalse(s.is_terminal())
            if s.is_chance_node():a=board[len(s.audit()['board'])];hist.append(('chance',a))
            else:a=1;hist.append(('action',a))
            s.apply_action(a)
        self.assertFalse(s.is_chance_node())
        a=max(s.legal_actions());hist.append(('action',a));s.apply_action(a)
        self.assertIn(1,s.legal_actions());hist.append(('action',1));s.apply_action(1)
        self.assertTrue(s.is_chance_node())
        node=n.Position(0,(0,1),(2,3),tuple(hist))
        expected=[]
        for c in range(8,52):
            z=old.base.prepare_state(self.native,law.game,private,prefix)
            for _,a in hist:z.apply_action(a)
            z.apply_action(c);self.assertTrue(z.is_terminal())
            expected.append(F(int(z.returns()[0]),2))
        law.max_runouts=44
        result=law.expand(node)
        self.assertIsInstance(result,t.Terminal)
        self.assertEqual(result.value,sum(expected)/44)
        r=t.enclose(node,law.expand,support=law.support,max_nodes=1)
        self.assertEqual(r['interval'],(result.value,)*2)
        self.assertEqual(r['unresolved'],0)
        law.max_runouts=43
        self.assertEqual(len(law.expand(node)),44)

    def test_private_mass_and_physical_card_removal(self):
        law=self.law(None)
        m=law.m;m.pairs=((2,3),(0,5),(4,5));m.leaves={0:({(0,1):F(1)},(F(1),F(100),F(3)),{(0,1):F(4)},(8,1))};m.mass={0:F(4)};m.residual=F(4)
        leaf=law.expand(None)[0][1];own=law.expand(leaf)[0][1]
        children=law.expand(own)
        self.assertEqual([(p,c.opponent) for p,c in children],[(F(1,4),(2,3)),(F(3,4),(4,5))])
        self.assertEqual(len(law.expand(children[0][1])),48)

if __name__=='__main__':unittest.main()
