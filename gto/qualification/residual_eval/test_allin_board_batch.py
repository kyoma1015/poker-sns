"""Native test of exact board-first all-in contribution against direct settlement."""
import os
import unittest
from fractions import Fraction as F
from math import comb
from gto.native.training import NativeGame
from gto.qualification.build import load
from gto.qualification import nonterminal_ev as n
from gto.qualification.multiplayer_scope import checked_config
from . import allin_board_batch as b, suit_orbit_rank as orbit
from .test_suit_orbit_rank import OrbitRank  # collected by existing native CI module


class Fixed:
    policy_digest='allin-board-fixture'


class BoardBatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,cls.native=load(os.environ.get('QUALIFICATION_BUILD','/tmp/native-qualification'))

    def test_exact_native_allin_contribution_and_partial_interval(self):
        game=NativeGame([100,100]);policy=Fixed()
        s=n._state(self.native,game,());jam=max(s.legal_actions());prefix=(jam,1)
        s=n._state(self.native,game,prefix);self.assertTrue(s.is_chance_node())
        a=s.audit();matched=min(a['live'])
        own={(48,49):F(2,3),(46,47):F(1,7)}
        pairs=((50,51),(48,50),(0,1));op=(F(2),F(3,5),F(4,9))
        groups={'X':list(own)};den=n.weighted_mass(groups,pairs,op,own)
        q=n.Decomposition(policy.policy_digest,0,groups,pairs,den,{'X':F(0)},{'X':F(0)},
            [n.Leaf(0,prefix,own,op,'allin_showdown',(F(-matched,2),F(matched)))],2,(F(-50),F(50)),'actual','fixture',0,0)
        q.identity=dict(game=checked_config(game),native_SHA=b.sha(self.native.__file__),source_SHA=b.sha(n.__file__))
        result=b.evaluate(self.native,game,policy,q,expected_digest=policy.policy_digest,verify_unchanged=lambda:True,max_boards=3,seconds=20)
        self.assertEqual(result['boards_integrated'],3);self.assertEqual(result['rank_evaluations'],3243)
        mass=ev=F(0)
        for i in range(3):
            board=b.board_at(i)
            for h,w in own.items():
                for o,v in zip(pairs,op):
                    if len(set(h+o+board))!=9:continue
                    s=n.base.prepare_state(self.native,game,h+o,prefix)
                    for c in board:
                        self.assertTrue(s.is_chance_node());s.apply_action(c)
                    self.assertTrue(s.is_terminal());m=w*v/comb(48,5);mass+=m;ev+=m*F(int(s.returns()[0]),2)
        row=result['rows']['X'];z=den['X']
        self.assertEqual(F(row['integrated']),mass/z)
        self.assertEqual(tuple(map(F,row['interval'])),((ev-50*(z-mass))/z,(ev+50*(z-mass))/z))
        self.assertFalse(result['formal_pass'])
        # One contiguous run must equal two independently computed disjoint ranges.
        a=b.evaluate(self.native,game,policy,q,expected_digest=policy.policy_digest,verify_unchanged=lambda:True,max_boards=1,start_board=0,seconds=20)
        d=b.evaluate(self.native,game,policy,q,expected_digest=policy.policy_digest,verify_unchanged=lambda:True,max_boards=2,start_board=1,seconds=20)
        self.assertEqual(a['board_plan'],d['board_plan'])
        self.assertEqual(a['board_plan'],result['board_plan'])
        self.assertEqual(a['board_plan']['law_sha256'],b.law_identity(q))
        before=b.law_identity(q);q.terminal['X']+=F(1,100)
        self.assertNotEqual(b.law_identity(q),before)
        q.terminal['X']-=F(1,100)
        # Trusted local receipt comparison in this test, not remote authentication.
        computed=[a['board_shard'],d['board_shard']]
        merged=b.shards.compose(a['board_plan'],computed,verify=lambda plan,receipt:plan==a['board_plan'] and receipt in computed)
        self.assertEqual(merged['boards_integrated'],3)
        for key in ('interval','interval_width','integrated','residual','eligible_allin_mass'):
            self.assertEqual(merged['rows']['X'][key],row[key])
        self.assertFalse(merged['formal_pass'])
        with self.assertRaises(ValueError):
            b.shards.compose(a['board_plan'],[a['board_shard'],result['board_shard']],verify=lambda p,s:True)
        with self.assertRaises(ValueError):
            b.evaluate(self.native,game,policy,q,expected_digest=policy.policy_digest,verify_unchanged=lambda:True,max_boards=2,start_board=b.TOTAL-1,seconds=20)

    def test_native_stream_driver_independent_settlement(self):
        from .board_shard_driver import evaluate_native
        game=NativeGame([100,100]);policy=Fixed()
        s=n._state(self.native,game,());prefix=(max(s.legal_actions()),1)
        matched=min(n._state(self.native,game,prefix).audit()['live'])
        h=(4,9);o=(27,38);own={h:F(3,5)};pairs=(o,);op=(F(7,11),)
        groups={'X':[h]};den=n.weighted_mass(groups,pairs,op,own)
        q=n.Decomposition(policy.policy_digest,0,groups,pairs,den,{'X':F(0)},{'X':F(0)},
            [n.Leaf(0,prefix,own,op,'allin_showdown',(F(-matched,2),F(matched)))],2,(F(-50),F(50)),'actual','fixture',0,0)
        q.identity=dict(game=checked_config(game),native_SHA=b.sha(self.native.__file__),source_SHA=b.sha(n.__file__))
        verified=[]
        def verify(plan,receipt):
            mass=ev=F(0)
            for i in range(receipt['start'],receipt['stop']):
                board=b.board_at(i)
                if len(set(h+o+board))!=9:continue
                state=n.base.prepare_state(self.native,game,h+o,prefix)
                for card in board:state.apply_action(card)
                self.assertTrue(state.is_terminal())
                m=own[h]*op[0]/comb(48,5);mass+=m;ev+=m*F(int(state.returns()[0]),2)
            self.assertEqual(receipt,b.shards.shard(plan,receipt['start'],receipt['stop'],{'X':mass},{'X':ev}))
            verified.append((receipt['start'],receipt['stop']));return True
        result=evaluate_native(self.native,game,policy,q,expected_digest=policy.policy_digest,
            verify_unchanged=lambda:True,verify=verify,check=lambda:True,
            start=7,board_limit=4,batch_size=2,max_batches=4,seconds_per_batch=20)
        self.assertEqual(verified,[(7,9),(9,11)])
        self.assertEqual((result['boards_integrated'],result['next_board'],result['stop_reason']),(4,11,'range_complete'))
        self.assertFalse(result['formal_pass'])

    def test_native_suit_orbit_arbitrary_reach_and_shard_identity(self):
        game=NativeGame([100,100]);policy=Fixed()
        root=n._state(self.native,game,());prefix=(max(root.legal_actions()),1)
        matched=min(n._state(self.native,game,prefix).audit()['live'])
        # Deliberately suit-asymmetric weights; two independent blocker cases.
        own={(48,49):F(2,3),(46,47):F(1,7)}
        pairs=((50,51),(48,50),(0,1));op=(F(2),F(3,5),F(4,9))
        groups={'X':list(own)};den=n.weighted_mass(groups,pairs,op,own)
        q=n.Decomposition(policy.policy_digest,0,groups,pairs,den,{'X':F(0)},{'X':F(0)},
            [n.Leaf(0,prefix,own,op,'allin_showdown',(F(-matched,2),F(matched)))],2,(F(-50),F(50)),'actual','fixture',0,0)
        binary_sha=b.sha(self.native.__file__)
        q.identity=dict(game=checked_config(game),native_SHA=binary_sha,source_SHA=b.sha(n.__file__))
        kwargs=dict(expected_digest=policy.policy_digest,verify_unchanged=lambda:True,seconds=20,board_order=orbit.ORDER)
        with self.assertRaises(ValueError):
            b.evaluate(self.native,game,policy,q,start_board=100000,max_boards=2,**kwargs)
        with self.assertRaises(ValueError):
            b.evaluate(self.native,game,policy,q,start_board=100000,max_boards=2,
                       verify_rank_suit_equivariance=lambda sha:False,**kwargs)
        kwargs['verify_rank_suit_equivariance']=lambda sha:sha==binary_sha
        start=100000;count=12
        r=b.evaluate(self.native,game,policy,q,start_board=start,max_boards=count,**kwargs)
        self.assertEqual(r['boards_integrated'],count)
        self.assertFalse(r['suit_invariant_reach'])
        self.assertEqual(r['rank_evaluations'],1081*count)
        self.assertEqual(r['native_rank_calls'],1081)
        self.assertNotEqual(r['board_plan']['engine_sha256'],b.engine_identity())
        mass=ev=F(0)
        for i in range(start,start+count):
            board=orbit.board_at(i)
            for h,w in own.items():
                for o,v in zip(pairs,op):
                    if len(set(h+o+board))!=9:continue
                    state=n.base.prepare_state(self.native,game,h+o,prefix)
                    for card in board:state.apply_action(card)
                    self.assertTrue(state.is_terminal())
                    m=w*v/comb(48,5);mass+=m;ev+=m*F(int(state.returns()[0]),2)
        self.assertEqual(r['board_shard'],b.shards.shard(r['board_plan'],start,start+count,{'X':mass},{'X':ev}))
        a=b.evaluate(self.native,game,policy,q,start_board=start,max_boards=5,**kwargs)
        d=b.evaluate(self.native,game,policy,q,start_board=start+5,max_boards=7,**kwargs)
        receipts=[a['board_shard'],d['board_shard']]
        merged=b.shards.compose(r['board_plan'],receipts,verify=lambda plan,receipt:receipt in receipts)
        self.assertEqual(merged['rows']['X']['interval'],r['rows']['X']['interval'])
        with self.assertRaises(ValueError):
            legacy=b.evaluate(self.native,game,policy,q,start_board=start,max_boards=1,
                expected_digest=policy.policy_digest,verify_unchanged=lambda:True)
            b.shards.compose(r['board_plan'],[legacy['board_shard']],verify=lambda p,s:True)

    def test_board_permutation_prefix_and_bounds(self):
        boards=[b.board_at(i) for i in range(4096)]
        self.assertEqual(len(set(boards)),4096)
        self.assertTrue(all(tuple(sorted(set(x)))==x and len(x)==5 for x in boards))
        for index in (-1,b.TOTAL,True):
            with self.assertRaises(ValueError):b.board_at(index)

if __name__=='__main__':unittest.main()
