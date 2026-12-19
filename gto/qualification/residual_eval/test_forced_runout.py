import unittest
from fractions import Fraction as F
from itertools import permutations
from .forced_runout import value

class State:
    def __init__(self,board=(4,5,6),remaining=(0,30)):
        self.board=board;self.remaining=remaining
    def is_terminal(self):return False
    def is_chance_node(self):return True
    def audit(self):return dict(board=self.board,live=[100-self.remaining[0],100-self.remaining[1]],remaining=self.remaining,dead=[0,0],folded=[False,False])

class Native:
    def rank7(self,cards):
        return [sum(c<13 for c in cards),sum(c for c in cards if c%2==0)%5]

class ForcedRunout(unittest.TestCase):
    def run_value(self,s=None,native=None,**kw):
        args=dict(hero=0,stacks=(100,100),bb=2,max_runouts=990,check=lambda:True);args.update(kw)
        return value(native or Native(),s or State(),(0,14,2,16),**args)
    def test_flop_matches_ordered_chance(self):
        s=State();n=Native();deck=[c for c in range(52) if c not in (0,14,2,16,*s.board)]
        scores=[]
        for tail in permutations(deck,2):
            x=n.rank7([0,14,*s.board,*tail]);y=n.rank7([2,16,*s.board,*tail]);scores.append((x>y)-(x<y))
        self.assertEqual(len(scores),1980)
        self.assertEqual(self.run_value(s),F(35*sum(scores),len(scores)))
        self.assertEqual(self.run_value(s,hero=1),-self.run_value(s))
    def test_turn_and_cap(self):
        s=State((4,5,6,7));self.assertIsNone(self.run_value(s,max_runouts=43))
        self.assertIsInstance(self.run_value(s,max_runouts=44),F)
    def test_remaining_bets_not_collapsed(self):
        self.assertIsNone(self.run_value(State(remaining=(20,30))))
    def test_preflop_not_collapsed(self):
        self.assertIsNone(self.run_value(State(())))
    def test_ties(self):
        class Tie:
            def rank7(self,cards):return [3,4]
        self.assertEqual(self.run_value(native=Tie()),0)
    def test_invalid_rank_rejected(self):
        class Invalid:
            def rank7(self,cards):return [True]
        with self.assertRaises(ValueError):self.run_value(native=Invalid())
    def test_guard_interrupts(self):
        checks=iter([True,True,False])
        with self.assertRaises(ValueError):self.run_value(check=lambda:next(checks))
    def test_bad_ledger_rejected(self):
        with self.assertRaises(ValueError):self.run_value(stacks=(99,100))
    def test_duplicate_card_rejected(self):
        with self.assertRaises(ValueError):self.run_value(State((0,5,6)))
    def test_disabled(self):
        self.assertIsNone(self.run_value(max_runouts=0))
