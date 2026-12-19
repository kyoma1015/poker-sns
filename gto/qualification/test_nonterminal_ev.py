import os,unittest,tempfile,time
from pathlib import Path
from fractions import Fraction as F
from gto.qualification import nonterminal_ev as n,fixed_action_ev as old

class JamThenFold:
    policy_digest='new-causal-fixture-not-original'
    def row(self,o,average=False):
        assert not o.board and not hasattr(o,'holes')
        a=max(o.actions) if o.actor==1 else (0 if 0 in o.actions else 1)
        return [F(int(k==a)) for k in o.actions]

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native fixture build required')
class NativeDecomposition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,cls.native=load(os.environ['QUALIFICATION_BUILD']);cls.game=NativeGame([100,100])
    def go(self,p=None,**kw):
        p=p or JamThenFold()
        return n.decompose(self.native,self.game,p,(),8,expected_digest=p.policy_digest,labels=('AA','AKs'),private_law=(((0,1),(2,3),(48,49)),(2,3,5)),**kw)
    def test_second_response_terminal_settlement_closes_old_width(self):
        q=self.go(max_nodes=2);r=q.enclose();self.assertEqual(q.expanded,2)
        for row in r['rows'].values():
            self.assertEqual(row['interval'],['-3','-3']);self.assertEqual(row['resolved_mass'],'1')
        self.assertEqual(old.cell_interval(F(1),F(0),0)['interval'],[-50.,50.])
        # Independent physical-deal rollout of the same NEW fixture only.
        from gto.qualification import frozen_all_action_ev as b
        import random
        deck=random.Random(1720261212).sample(range(52),52)
        self.assertEqual(b.action_value(self.native,self.game,JamThenFold(),deck,(),8,0,1),-6)
        self.assertEqual(r['formal_precision_cells'],0);self.assertIsNone(r['full_native_BR_upper'])
    def test_budget_stops_preserve_exact_private_mass(self):
        shallow=self.go(max_nodes=1).enclose();full=self.go(max_nodes=2).enclose()
        self.assertEqual(shallow['unresolved_leaves'],1)
        for label,row in shallow['rows'].items():
            a,b=map(F,row['interval']);x=F(full['rows'][label]['EV']);self.assertLessEqual(a,x);self.assertGreaterEqual(b,x)
        with self.assertRaisesRegex(ValueError,'non-Fold non-Jam'):
            n.decompose(self.native,self.game,JamThenFold(),(),102,expected_digest=JamThenFold.policy_digest)
    def test_partial_caller_bounds_do_not_hide_physical_fallback_or_invent_EV(self):
        q=self.go(max_nodes=1);r=q.enclose({(0,'AA'):(F(-3),F(-3))})
        self.assertTrue(r['physical_fallback_used']);self.assertFalse(r['caller_uniform_evidence_verified'])
        row=r['rows']['AA'];self.assertIsNone(row['EV']);self.assertFalse(row['exact_without_continuation'])
        self.assertEqual(row['conditional_point_if_caller_evidence'],'-3')
        with self.assertRaises(ValueError):q.enclose({(0,'AA'):(-100,100)})
    def test_timeout_never_publishes_a_partial_response_distribution(self):
        from unittest.mock import patch
        clock=[0.]
        class Slow(JamThenFold):
            def row(self,o,average=False):
                clock[0]=2.;return super().row(o,average)
        with patch.object(n.time,'monotonic',side_effect=lambda:clock[0]):
            q=self.go(Slow(),max_seconds=1);r=q.enclose()
        self.assertEqual(q.expanded,0);self.assertEqual(q.response_rows,1)
        self.assertEqual(q.leaves[0].kind,'time_budget')
        for row in r['rows'].values():self.assertEqual(row['interval'],['-50','50']);self.assertIsNone(row['EV'])
    def test_actual_zero_reach_is_not_counterfactual_EV(self):
        class P:
            policy_digest='zero-own-reach-fixture'
            def row(self,o,average=False):
                a=23 if o.actor==1 and 23 in o.actions else 1
                return [F(int(k==a)) for k in o.actions]
        args=dict(expected_digest=P.policy_digest,labels=('AA',),private_law=(((0,1),(2,3)),(1,2)))
        actual=n.decompose(self.native,self.game,P(),(8,23),1,target='actual',**args).enclose()
        cf=n.decompose(self.native,self.game,P(),(8,23),1,target='counterfactual',**args).enclose()
        self.assertIsNone(actual['rows']['AA']['interval']);self.assertEqual(actual['rows']['AA']['status'],'ZERO_ACTUAL_REACH')
        self.assertIsNotNone(cf['rows']['AA']['interval']);self.assertEqual(cf['target'],'counterfactual')
    def test_conditional_mixed_responses_match_independent_pair_enumeration(self):
        class P:
            policy_digest='mixed-blocker-fixture'
            def row(self,o,average=False):
                if o.actor==0:return [F(int(k==0)) for k in o.actions]
                p=F(1+(sum(o.own)%3),4)
                return [p if k==0 else 1-p if k==102 else F(0) for k in o.actions]
        q=self.go(P(),max_nodes=2);out=q.enclose()
        from gto.qualification import frozen_all_action_ev as b
        for label,group in q.groups.items():
            z=total=F(0)
            for own in group:
                for op,w in zip(q.pairs,(2,3,5)):
                    if set(own)&set(op):continue
                    s=b.prepare_state(self.native,self.game,list(own+op), (8,))
                    p=F(1+sum(op)%3,4)
                    s.apply_action(0);profit=F(int(s.returns()[0]),2)
                    total+=w*(p*profit+(1-p)*F(-3));z+=w
            self.assertEqual(F(out['rows'][label]['EV']),total/z)
    def test_exact_private_rank_prefix_matches_full_native_dense_pairs(self):
        from gto.qualification import active_chance as ac,public_chance_solver as pcs
        from gto.abstract import model
        with tempfile.TemporaryDirectory() as d:
            lib=ac.build(str(Path(d)/'build'));board=[0,5,10,15,20];block=pcs.block(lib,board,1.)
            holes=[tuple(map(int,h)) for h in block['holes']];ranks=list(map(int,block['ranks']))
            groups=dict(zip(model.CLASSES,model.classes()));own={h:F(i%4) for i,h in enumerate(holes)};opp={h:F((i*7)%6) for i,h in enumerate(holes)}
            tick=time.process_time();v=n.rank_prefix_numerators(holes,ranks,own,opp,groups,-3,6);prefix_CPU=time.process_time()-tick
            # Independent native ranks + dense 1,070,190 legal private pairs.
            native_ranks=[self.native.rank7(list(h)+board) for h in holes];masks=[(1<<a)|(1<<b) for a,b in holes]
            labels={tuple(h):k for k,hs in groups.items() for h in hs};dense={k:0 for k in groups};count=0;tick=time.process_time()
            for i,h in enumerate(holes):
                for j,op in enumerate(holes):
                    if masks[i]&masks[j]:continue
                    count+=1;payoff=3 if native_ranks[i]>native_ranks[j] else -3 if native_ranks[i]<native_ranks[j] else 0
                    dense[labels[h]]+=int(own[h])*int(opp[op])*payoff
            dense_CPU=time.process_time()-tick
            self.assertEqual(count,1070190);self.assertEqual(v,dense)
            print('NEW_NONTERMINAL_PRIVATE_VECTOR_FIXTURE',dict(hands=1081,legal_pairs=count,prefix_CPU=prefix_CPU,dense_CPU=dense_CPU,original_policy_cells=0),flush=True)

class ExactWeightedMass(unittest.TestCase):
    def test_shared_blocker_sums_equal_pair_enumeration(self):
        groups={'x':[(0,1),(0,2),(3,4)],'y':[(5,6)]};pairs=((0,1),(1,3),(4,5),(6,7));weights=(F(1,3),F(2,5),F(5,7),F(3,11));own={h:F(i+1,7) for i,h in enumerate(sum(groups.values(),[]))}
        got=n.weighted_mass(groups,pairs,weights,own)
        want={k:sum((own[h]*w for h in hs for op,w in zip(pairs,weights) if not set(h)&set(op)),F(0)) for k,hs in groups.items()}
        self.assertEqual(got,want)
    def test_board_first_private_first_normalization_ratio(self):
        import math
        self.assertEqual(n.RATIO,F(math.comb(52,5),math.comb(48,5)))

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native fixture build required')
class BoardContinuation(unittest.TestCase):
    def test_allin_component_native_settlement_short_stack_and_unknown_branch(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification import active_chance as ac
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        class CallJam:
            policy_digest='new-allin-leaf-fixture'
            def row(self,o,average=False):
                assert not o.board and not hasattr(o,'holes')
                a=max(o.actions) if o.actor==1 else 1
                return [F(int(k==a)) for k in o.actions]
        with tempfile.TemporaryDirectory() as d:
            lib=ac.build(str(Path(d)/'build'));board=[0,5,10,15,20]
            for stacks in ([100,100],[14,10],[14,8]):
                game=NativeGame(stacks);p=CallJam()
                q=n.decompose(native,game,p,(),8,expected_digest=p.policy_digest,labels=('AA','AKs'),max_nodes=2,private_law=(((0,1),(2,3),(48,49)),(2,3,5)))
                self.assertEqual(len(q.leaves),1);self.assertEqual(q.leaves[0].kind,'allin_showdown')
                got=n.board_components(q,lib,board)
                for label,group in q.groups.items():
                    numerator=F(0)
                    for h in group:
                        for op,w in zip(q.pairs,(2,3,5)):
                            if set(h)&set(op) or (set(h)|set(op))&set(board):continue
                            s=n.base.prepare_state(native,game,list(h+op),q.leaves[0].prefix)
                            for _ in range(12):
                                if s.is_terminal():break
                                self.assertTrue(s.is_chance_node());s.apply_action(board[len(s.audit()['board'])])
                            self.assertTrue(s.is_terminal());numerator+=w*F(int(s.returns()[0]),2)
                    self.assertEqual(F(got['rows'][label]['sample']),n.RATIO*numerator/q.den[label])
                    self.assertTrue(got['rows'][label]['complete_action_sample'])
                self.assertEqual(got['board_vectors'],1)
            class Check:
                policy_digest='postflop-unknown-fixture'
                def row(self,o,average=False):return [F(int(k==1)) for k in o.actions]
            q=n.decompose(native,NativeGame([100,100]),Check(),(),1,expected_digest=Check.policy_digest,labels=('AA',),private_law=(((0,1),(2,3)),(1,1)))
            x=n.board_components(q,lib,board)['rows']['AA'];self.assertIsNone(x['sample']);self.assertEqual(x['unknown_mass'],'1')
            with self.assertRaises(ValueError):n.board_components(q,lib,[0,0,1,2,3])

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native fixture build required')
class SharedBoard(unittest.TestCase):
    def test_actions_reuse_one_rank_vector_without_profile_transfer(self):
        from unittest.mock import patch
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification import active_chance as ac,public_chance_solver as pcs
        _,native=load(os.environ['QUALIFICATION_BUILD']);p=JamThenFold();game=NativeGame([100,100]);law=(((0,1),(2,3)),(1,2))
        qs=[n.decompose(native,game,p,(),a,expected_digest=p.policy_digest,labels=('AA',),private_law=law,max_nodes=2) for a in (8,9)]
        with tempfile.TemporaryDirectory() as d:
            lib=ac.build(str(Path(d)/'build'))
            with patch.object(pcs,'block',wraps=pcs.block) as block:
                got=n.shared_board_components(qs,lib,[0,5,10,15,20]);self.assertEqual(block.call_count,0)
            self.assertEqual([F(x['rows']['AA']['sample']) for x in got['action_components']],[F(-3),F(-7,2)])
            class CallJam:
                policy_digest='shared-allin-fixture'
                def row(self,o,average=False):
                    a=max(o.actions) if o.actor==1 else 1
                    return [F(int(k==a)) for k in o.actions]
            qa=[n.decompose(native,game,CallJam(),(),a,expected_digest=CallJam.policy_digest,labels=('AA',),private_law=law,max_nodes=2) for a in (8,9)]
            with patch.object(pcs,'block',wraps=pcs.block) as block:
                shared=n.shared_board_components(qa,lib,[0,5,10,15,20]);self.assertEqual(block.call_count,1)
            self.assertEqual(shared['board_vectors'],1)
            self.assertEqual(shared['action_components'][0]['rows'],shared['action_components'][1]['rows'])
            wrong=n.decompose(native,NativeGame([14,10]),p,(),8,expected_digest=p.policy_digest,labels=('AA',),private_law=law,max_nodes=2)
            with self.assertRaises(ValueError):n.shared_board_components([qs[0],wrong],lib,[0,5,10,15,20])

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native fixture build required')
class Priority(unittest.TestCase):
    def test_same_node_budget_resolves_high_mass_low_branch_cost_first(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        class P:
            policy_digest='new-priority-fixture'
            def row(self,o,average=False):
                if o.actor==1:return [F(1,2) if a in (20,102) else F(0) for a in o.actions]
                a=0 if o.price==100 else 1
                return [F(int(k==a)) for k in o.actions]
        args=dict(expected_digest=P.policy_digest,labels=('AA',),private_law=(((0,1),(2,3)),(1,1)),max_nodes=2)
        fifo=n.decompose(native,NativeGame([100,100]),P(),(),8,priority='fifo',**args).enclose()
        smart=n.decompose(native,NativeGame([100,100]),P(),(),8,priority='mass_per_cost',**args).enclose()
        f=list(map(F,fifo['rows']['AA']['interval']));s=list(map(F,smart['rows']['AA']['interval']))
        self.assertEqual(f[1]-f[0],100);self.assertEqual(s[1]-s[0],50)
        self.assertEqual(smart['rows']['AA']['resolved_mass'],'1/2')
        self.assertEqual(fifo['expanded_public_nodes'],smart['expanded_public_nodes'])
