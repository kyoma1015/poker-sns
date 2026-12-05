import os,unittest
from fractions import Fraction
from types import SimpleNamespace
from gto.qualification import call_dominance as d


class EquityEventProof(unittest.TestCase):
    def test_every_rank_case_and_exact_suit_counts(self):
        p=d.proof();self.assertEqual(p['rank_cases'],8281);self.assertEqual(Fraction(p['min_twice_equity_board_count'],p['denominator']),d.FLOOR);self.assertGreater(d.FLOOR,Fraction(1,100))


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NativeDominance(unittest.TestCase):
    def test_all_minimum_events_win_in_independent_native_ranker(self):
        from gto.qualification.build import load
        _,native=load(os.environ['QUALIFICATION_BUILD']);count=0
        for own,opp,board in d.worst_case_boards():
            self.assertEqual(len(set(own+opp+board)),9);self.assertGreater(native.rank7(own+board),native.rank7(opp+board));count+=1
        self.assertEqual(count,20286)

    def test_terminal_small_call_and_scope_guards(self):
        from gto.qualification.build import load
        from gto.qualification.native_mccfr import betting
        from gto.qualification.policy import act
        from gto.qualification.public_response import observe
        from gto.native.training import NativeGame
        rules,_=load(os.environ['QUALIFICATION_BUILD']);base=SimpleNamespace(policy_digest='test-only',row=lambda o,a=False:[float(x==0) for x in o.actions])
        p=d.Policy(base,NativeGame([100,100]),chance_law='uniform52')
        for opening,force in [(101,True),(100,True),(99,False)]:
            b=betting(rules);act(b,opening);act(b,102);o=observe(b,(8,13),[])
            self.assertEqual(d.eligible(o),force);self.assertEqual(p.row(o),[0.,1.] if force else [1.,0.])
        for game,kwargs in [(NativeGame([100]*3),{}),(NativeGame([100,100],rake_num=1,rake_den=20),{}),(NativeGame([100,100]),{'utility':'ICM'})]:
            with self.assertRaises(ValueError):d.Policy(base,game,chance_law='uniform52',**kwargs)
        with self.assertRaises(ValueError):d.Policy(base,NativeGame([100,100]),chance_law='finite_catalog')
