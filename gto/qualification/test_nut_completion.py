import copy,itertools,os,unittest
from fractions import Fraction as F
from types import SimpleNamespace
from gto.qualification import nut_completion as n,river_frontier as r
from gto.qualification.policy import act,legal
from gto.qualification.public_response import observe


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NutCompletion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        cls.rules,cls.native=load(os.environ['QUALIFICATION_BUILD']);cls.game=NativeGame([100,100])
        cls.base=SimpleNamespace(rules=cls.rules,policy_digest='independent-test-base',row=lambda o,a=False:[1./len(o.actions)]*len(o.actions))

    def test_worst_equity_exact_all990_private_pairs_no_hidden_hand(self):
        policy=n.Policy(self.base,self.game,native=self.native)
        for board,own in [([0,5,10,15,20],[16,24]),([0,5,10,15,20],[48,49]),([32,36,40,44,48],[0,1])]:
            score=self.native.rank7(own+board);pool=[c for c in range(52) if c not in own+board]
            values=[F(1) if score>self.native.rank7(list(h)+board) else F(1,2) if score==self.native.rank7(list(h)+board) else F(0) for h in itertools.combinations(pool,2)]
            self.assertEqual(len(values),990);self.assertEqual(policy.minimum_equity(own,board),min(values))
        with self.assertRaises(ValueError):policy.minimum_equity([0,1],[0,5,10,15,20])
        self.assertLessEqual(len(policy.cache),4)

    def test_complete_private_BR_gate_and_native_call_payoff(self):
        game=r.River(self.rules,self.native,[0,5,10,15,20],pool=[16,17,24,25,28,33]);Q=1024
        policy=n.Policy(self.base,self.game,native=self.native)
        before,prior,_=game.policy(self.base,Q,prior_mode='intervened');after,_,_=game.policy(policy,Q,prior_mode='intervened')
        old=sum(game.bound(before,prior,Q,p)['BR_interval'][1] for p in (0,1));new=sum(game.bound(after,prior,Q,p)['BR_interval'][1] for p in (0,1));self.assertLess(new,old-.1)
        b=copy.deepcopy(game.root);act(b,max(legal(b)));o=observe(b,(16,24),game.board)
        self.assertGreater(policy.river_gain_lower(o),0);self.assertEqual(policy.row(o),[0.,1.])
        # Native utility basis against every legal opponent pair (terminal ranks
        # only). Equal pots/short-all-in/refund independently covered by native
        # public-tree tests; this asserts the exact card-specific dominance gain.
        for opp in itertools.combinations([c for c in range(52) if c not in list(o.own)+list(o.board)],2):
            ranks=[0,0];ranks[o.actor]=self.native.rank7(list(o.own)+list(o.board));ranks[1-o.actor]=self.native.rank7(list(opp)+list(o.board))
            fold=copy.deepcopy(b);act(fold,0);call=copy.deepcopy(b);act(call,1)
            gain=F(call.settle(ranks,True)['net'][o.actor]-fold.settle(ranks,True)['net'][o.actor],b.rules.bb)
            self.assertGreaterEqual(gain,policy.river_gain_lower(o))
        from gto.native.training import NativeGame
        with self.assertRaises(ValueError):n.Policy(self.base,NativeGame([100]*3),native=self.native)
