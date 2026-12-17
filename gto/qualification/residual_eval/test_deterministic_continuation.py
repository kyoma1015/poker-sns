import os,unittest
from fractions import Fraction as F
from gto.qualification.build import load
from gto.native.training import NativeGame
from gto.qualification.residual_eval.deterministic_continuation import integrate

class Checkdown:
    policy_digest='new-deterministic-checkdown-fixture'
    def row(self,o,average=False):
        assert not hasattr(o,'holes') and len(o.own)==2
        return [F(int(a==1)) for a in o.actions]

class ExactContinuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):_,cls.native=load(os.environ['QUALIFICATION_BUILD'])
    def run_case(self,**kw):
        p=kw.pop('policy',Checkdown());d=dict(public_board=[8,21,30,39],public_prefix=[1]*4,
            hero=0,expected_digest=p.policy_digest,verify_unchanged=lambda:True,max_seconds=5)
        d.update(kw);law=d.pop('private_law',[(((48,49),(0,1)),F(1))])
        return integrate(self.native,NativeGame([4,4]),p,law,**d)
    def test_all_44_rivers_close_mass_and_remove_statistical_floor(self):
        r=self.run_case()
        type(self).complete_example=r
        self.assertEqual(r['status'],'EXACT_COMPLETE');self.assertEqual(r['terminal_paths'],44)
        self.assertEqual(r['chance_nodes'],1);self.assertEqual(r['residual_mass'],'0')
        self.assertEqual(F(r['EV']),F(10,11));self.assertEqual(list(map(F,r['EV_interval'])),[F(10,11)]*2)
        self.assertEqual(r['certified_payoff_support'],['-1','1']);self.assertEqual(F(r['exact_payoff_variance']),F(21,121))
        self.assertIsNone(r['private_law_error_upper']);self.assertIsNone(r['full_native_BR_upper']);self.assertFalse(r['formal_pass'])
    def test_private_mixture_is_integrated_exactly_not_best_world_selected(self):
        r=self.run_case(private_law=[(((48,49),(0,1)),F(1,3)),(((48,49),(24,32)),F(2,3))])
        self.assertEqual(r['terminal_paths'],88);self.assertEqual(F(r['EV']),F(-4,11))
        self.assertEqual(F(r['exact_payoff_variance']),F(105,121))
    def test_budget_partial_mass_never_becomes_certificate_or_observed_support(self):
        r=self.run_case(max_nodes=10)
        self.assertEqual(F(r['terminal_mass'])+F(r['residual_mass']),1)
        self.assertGreater(F(r['residual_mass']),0);self.assertLess(F(r['residual_mass']),1)
        self.assertEqual(r['status'],'INCOMPLETE_NO_CERTIFICATE')
        for key in ('EV','EV_interval','certified_payoff_support','exact_payoff_variance','conditional_future_chance_error_upper'):
            self.assertIsNone(r[key])
    def test_false_mutation_card_removal_and_unnormalized_law_fail_closed(self):
        with self.assertRaises(ValueError):self.run_case(verify_unchanged=lambda:False)
        p=Checkdown()
        def mutate(o,average=False):
            p.policy_digest='changed';return [F(int(a==1)) for a in o.actions]
        p.row=mutate
        with self.assertRaises(ValueError):self.run_case(policy=p)
        for law in ([(((48,49),(0,48)),F(1))],[(((48,49),(0,1)),F(1,2))]):
            with self.assertRaises(ValueError):self.run_case(private_law=law)
        with self.assertRaises(ValueError):self.run_case(public_board=[8,21,30,48])
    def test_river_condition_has_no_new_chance_and_prefix_does_not_leak_future(self):
        r=self.run_case(public_board=[8,21,30,39,44],public_prefix=[1]*6)
        self.assertEqual(r['chance_nodes'],0);self.assertEqual(r['terminal_paths'],1);self.assertEqual(r['EV'],'1')
        with self.assertRaises(ValueError):self.run_case(public_board=[8,21,30,39,44],public_prefix=[1]*4)

    def test_two_through_nine_seats_unequal_ante_rake_future_law_matches_native(self):
        from gto.qualification.multiplayer_joint import clone_native
        for n in range(2,10):
            with self.subTest(players=n):
                game=NativeGame([8+2*(p%2) for p in range(n)],bba=2,rake_num=1,rake_den=10)
                holes=tuple((2*p,2*p+1) for p in range(n));board=[32,37,42,47]
                state=self.native.NativeState(game)
                for hand in holes:
                    for c in hand:state.apply_action(c)
                prefix=[]
                while len(state.audit()['board'])<4:
                    if state.is_chance_node():state.apply_action(board[len(state.audit()['board'])])
                    else:prefix.append(1);state.apply_action(1)
                rivers=sorted(set(range(52))-set(c for h in holes for c in h)-set(board));oracle=F(0)
                for river in rivers:
                    first=[c for h in holes for c in h]+board+[river]
                    deck=first+[c for c in range(52) if c not in first]
                    other=clone_native(self.native,game,deck,state)
                    while not other.is_terminal():
                        other.apply_action(river if other.is_chance_node() else 1)
                    oracle+=F(int(other.returns()[0]),2*len(rivers))
                p=Checkdown();r=integrate(self.native,game,p,[(holes,F(1))],public_board=board,
                    public_prefix=prefix,hero=0,expected_digest=p.policy_digest,verify_unchanged=lambda:True,max_seconds=5)
                self.assertEqual(F(r['EV']),oracle);self.assertEqual(r['terminal_paths'],52-2*n-4)
                self.assertEqual(r['residual_mass'],'0');self.assertEqual(r['conditional_future_chance_error_upper'],0)

    def test_hu50_full_turn_river_checkdown_matches_independent_990_board_oracle(self):
        import itertools
        from gto.qualification.multiplayer_joint import clone_native
        game=NativeGame([100,100]);holes=((48,49),(0,1));board=[8,21,30]
        state=self.native.NativeState(game)
        for c in (48,49,0,1):state.apply_action(c)
        for a in (1,1):state.apply_action(a)
        for c in board:state.apply_action(c)
        remaining=sorted(set(range(52))-set((48,49,0,1))-set(board));total=0;count=0
        for turn,river in itertools.combinations(remaining,2):
            first=[48,49,0,1]+board+[turn,river];deck=first+[c for c in range(52) if c not in first]
            other=clone_native(self.native,game,deck,state)
            while not other.is_terminal():other.apply_action(deck[4+len(other.audit()['board'])] if other.is_chance_node() else 1)
            total+=int(other.returns()[0]);count+=1
        p=Checkdown();r=integrate(self.native,game,p,[(holes,F(1))],public_board=board,
            public_prefix=[1,1],hero=0,expected_digest=p.policy_digest,verify_unchanged=lambda:True,max_seconds=10)
        self.assertEqual(count,990);self.assertEqual(r['terminal_paths'],1980)
        self.assertEqual(F(r['EV']),F(total,2*count));self.assertEqual(r['residual_mass'],'0')
        self.assertEqual(r['certified_payoff_support'],['-1','1'])
        type(self).flop_example=r
