"""Independent synthetic fixture: no snapshot, archive, learning or network."""
import copy,os,random,unittest
from fractions import Fraction as F
from gto.native.training import NativeGame
from gto.qualification.build import load
from gto.qualification.multiplayer_joint import observation,clone_native
from . import street_terminal_credit as c,residual_rollout as old

class Math(unittest.TestCase):
    def test_atomic_tail_exact_expectation(self):
        # Full tree EV 1/4*10 + 1/4*(-2) + 1/2*4 = 4.
        tree={'root':[(F(1,4),'a'),(F(1,4),'b'),(F(1,2),'sub')],'sub':[(F(1),'d')]}
        values={'a':10,'b':-2,'d':4}
        full=c.partition('root',expand=lambda n,_:tree[n],pay=values.get,choose=lambda n:0,check=lambda:None)
        self.assertEqual((full.terminal,full.remaining,full.state),(F(4),0,None))
        part=c.partition('root',expand=lambda n,_:tree[n],pay=values.get,choose=lambda n:0,check=lambda:None,max_rows=1)
        self.assertEqual((part.terminal,part.remaining,part.state),(F(2),F(1,2),'sub'))
        self.assertEqual(part.terminal+part.remaining*4,full.terminal)
    def test_exact_tail_weighting_and_cap(self):
        tree={'x':[(F(1,4),'dead'),(F(1,4),'left'),(F(1,2),'right')]}
        tail=[]
        for draw in range(3):
            result=c.partition('x',expand=lambda n,_:tree[n],pay={'dead':F(7)}.get,choose=lambda n:(self.assertEqual(n,3) or draw),check=lambda:None,max_rows=1)
            self.assertEqual(result.remaining,F(3,4))
            tail.append(result.terminal+result.remaining*{'left':-5,'right':8}[result.state])
        self.assertEqual(sum(tail,F(0))/3,F(1,4)*7+F(1,4)*-5+F(1,2)*8)
    def test_bad_rows_rejected_and_empty_wide_tail(self):
        for weights in [(F(1,2),F(1,4)),(F(1),F(0)),(.5,.5)]:
            with self.assertRaises(ValueError):c.partition(0,expand=lambda n,_:list(zip(weights,(1,2))),pay=lambda n:None if n==0 else 1,choose=lambda n:0,check=lambda:None)
        x=c.partition(0,expand=lambda n,cap:None,pay=lambda n:None,choose=lambda n:0,check=lambda:None)
        self.assertEqual((x.remaining,x.rows,x.state),(1,0,0))
    def test_no_partial_result_on_interrupted_guard(self):
        def fail():raise TimeoutError('fixture')
        with self.assertRaises(TimeoutError):c.partition(0,expand=lambda n,cap:[],pay=lambda n:None,choose=lambda n:0,check=fail)
    def test_aggregate_bounds(self):
        x=c.empty_stats();self.assertTrue(c.checked_stats(x,0))
        x.update(draws=1,street_splits=2,expanded_rows=4,native_edges=6,conditional_mass_grid_lower_sum=c.GRID)
        self.assertTrue(c.checked_stats(x,1))
        for k,v in (('draws',2),('closed_streets',2),('street_splits',4),('expanded_rows',9),('native_edges',49),('conditional_mass_grid_lower_sum',c.GRID+1)):
            with self.subTest(k=k),self.assertRaises(ValueError):c.checked_stats(dict(x,**{k:v}),1)

class Policy:
    policy_digest='synthetic-fixed-street'
    def row(self,o,average=False):
        # On any street, choose check/call and a small raise if legal;
        # facing a bet choose Fold or Call. Exact synthetic branch law.
        if 0 in o.actions:return [F(1,3) if a==0 else F(2,3) if a==1 else F(0) for a in o.actions]
        bets=[a for a in o.actions if a>1]
        return [F(1,2) if a==1 and bets or bets and a==bets[0] else F(1) if a==1 else F(0) for a in o.actions]

class Native(unittest.TestCase):
    @classmethod
    def setUpClass(cls):_,cls.native=load(os.environ.get('QUALIFICATION_BUILD','/tmp/native-qualification'))
    def setUp(self):
        self.game=NativeGame([100,100]);self.cfg=old._config(self.game)
        self.deck=list(range(52));random.Random(712).shuffle(self.deck);self.policy=Policy()
    def start(self,street):
        s=old.base.prepare_state(self.native,self.game,self.deck,(8,23,38,1))
        while s.is_chance_node():s.apply_action(self.deck[4+len(s.audit()['board'])])
        while s.audit()['round']<street:
            s.apply_action(1)
            while s.is_chance_node():s.apply_action(self.deck[4+len(s.audit()['board'])])
        return s
    def oracle(self,state,hero,stop_at_chance):
        # Independently exhaustive same-street decision expansion.
        if state.is_terminal():return F(int(state.returns()[hero]),2),F(1)
        if state.is_chance_node() and stop_at_chance:return F(0),F(0)
        if state.is_chance_node():
            state.apply_action(self.deck[4+len(state.audit()['board'])]);return self.oracle(state,hero,False)
        obs=observation(state);row=old.base.exact_row(self.policy,obs);v=m=F(0)
        for a,w in zip(obs.actions,row):
            if not w:continue
            s=clone_native(self.native,self.game,self.deck,state);s.apply_action(a)
            x,y=self.oracle(s,hero,stop_at_chance);v+=w*x;m+=w*y
        return v,m
    def test_expanded_preflop_budgets_remove_global_mass_in_rfi_and_3bet(self):
        from gto.qualification.nonterminal_ev import decompose
        from . import raise_plan as p,estimator_plan as e
        class Wide:
            policy_digest='synthetic-preflop-wide'
            def row(self,o,average=False):
                w=[F(1) if a in (0,1) else F(1,30) for a in o.actions]
                return [v/sum(w) for v in w]
        policy=Wide();law=(((0,1),(4,5),(8,9),(12,13),(16,17)),(F(1),)*5)
        for ctx,prefix,action in p.CONTEXTS:
            values=[]
            for name in (e.PAIR_POPULATION,e.PAIR_STREET):
                q=decompose(self.native,self.game,policy,prefix,action,expected_digest=policy.policy_digest,
                    labels=('AA','AKs','72o','K7s'),private_law=law,**p.budget_for(name,dict(context=ctx,prefix=prefix,action=action)))
                values.append(q)
            before,after=values
            self.assertEqual(before.den,after.den)
            for h,z in before.den.items():self.assertGreaterEqual(after.terminal_mass[h],before.terminal_mass[h])
            if ctx!='vs_3bet10p5':self.assertTrue(any(after.terminal_mass[h]>before.terminal_mass[h] for h in before.den))
            self.assertLessEqual(after.expanded,48)

    def test_live_slots_credit_terminal_and_reuse_capacity_exactly(self):
        from gto.qualification import nonterminal_ev as n
        class Mixed:
            policy_digest='synthetic-live-slots-fold-call-jam'
            def row(self,o,average=False):
                if o.actor==0:return [F(int(a==0)) for a in o.actions]
                return [F(1,3) if a in (0,1,max(o.actions)) else F(0) for a in o.actions]
        p=Mixed();law=(((0,1),(4,5),(8,9),(48,49)),(F(2),F(3),F(5),F(7)))
        args=dict(expected_digest=p.policy_digest,labels=('AA','AKs'),private_law=law,max_nodes=2)
        old=n.decompose(self.native,self.game,p,(),8,max_edges=1,**args)
        live=n.decompose(self.native,self.game,p,(),8,max_edges=1,priority=n.LIVE_FRONTIER,**args)
        full=n.decompose(self.native,self.game,p,(),8,max_edges=128,**args)
        self.assertEqual(old.expanded,0)
        self.assertEqual(live.expanded,2)
        self.assertEqual(live.den,full.den);self.assertEqual(live.terminal_mass,full.terminal_mass);self.assertEqual(live.terminal,full.terminal)
        self.assertEqual(len(live.leaves),1)
        self.assertEqual(live.leaves[0].kind,'postflop_continuation')
        for h,z in live.den.items():
            self.assertEqual(live.terminal_mass[h],F(2,3)*z)
            self.assertEqual(live.terminal[h],F(-2,3)*z)
        self.assertEqual(live.enclose()['formal_precision_cells'],0)

    def test_live_slots_do_not_publish_partial_row_on_capacity_or_timeout(self):
        from gto.qualification import nonterminal_ev as n
        from unittest.mock import patch
        class Wide:
            policy_digest='synthetic-over-capacity'
            def row(self,o,average=False):
                actions=(0,)+tuple(a for a in o.actions if a>1)[:4]
                return [F(1,len(actions)) if a in actions else F(0) for a in o.actions]
        p=Wide();args=dict(expected_digest=p.policy_digest,labels=('AA','AKs'),
            private_law=(((0,1),(4,5)),(F(1),F(2))),max_nodes=4,priority=n.LIVE_FRONTIER)
        q=n.decompose(self.native,self.game,p,(),8,max_edges=1,**args)
        self.assertEqual(q.expanded,0);self.assertEqual(len(q.leaves),1)
        self.assertEqual(q.leaves[0].kind,'edge_budget')
        self.assertEqual(q.terminal_mass,dict.fromkeys(q.den,F(0)))
        clock=[0.];calls=[0];mass=n.weighted_mass
        def timed_mass(*a,**kw):
            result=mass(*a,**kw);calls[0]+=1
            if calls[0]==3:clock[0]=2.
            return result
        with patch.object(n.time,'monotonic',side_effect=lambda:clock[0]),patch.object(n,'weighted_mass',side_effect=timed_mass):
            q=n.decompose(self.native,self.game,p,(),8,max_edges=128,max_seconds=1,**args)
        self.assertEqual(q.expanded,0);self.assertEqual(q.leaves[0].kind,'time_budget')
        self.assertEqual(q.terminal_mass,dict.fromkeys(q.den,F(0)))
        self.assertTrue(all(row['mass_partition_verified'] for row in q.enclose()['rows'].values()))

    def test_reused_frontier_improves_all_three_raise_contexts(self):
        from gto.qualification.nonterminal_ev import decompose
        from . import raise_plan as p,estimator_plan as e
        class Wide:
            policy_digest='synthetic-frontier-reuse-weighted'
            def row(self,o,average=False):
                w=[F(2+(sum(o.own)%4),4) if a==0 else F(1+(sum(o.own)%3),3) if a==1 else F(1+((a+sum(o.own))%3),80) for a in o.actions]
                return [v/sum(w) for v in w]
        policy=Wide();law=(((0,1),(4,5),(8,9),(12,13),(16,17)),tuple(F(i+1,7) for i in range(5)))
        for ctx,prefix,action in p.CONTEXTS:
            unit=dict(context=ctx,prefix=prefix,action=action)
            before,after=[decompose(self.native,self.game,policy,prefix,action,expected_digest=policy.policy_digest,
                labels=p.LABELS,private_law=law,**p.budget_for(plan,unit)) for plan in (e.PAIR_STREET,e.PAIR_REUSE)]
            self.assertEqual(before.den,after.den)
            self.assertLessEqual(len(after.leaves),129)
            self.assertLessEqual(after.expanded,p.budget_for(e.PAIR_REUSE,unit)['max_nodes'])
            for h,z in before.den.items():
                if z:
                    self.assertGreater(after.terminal_mass[h],before.terminal_mass[h])
                    old_width=F(before.enclose()['rows'][h]['interval'][1])-F(before.enclose()['rows'][h]['interval'][0])
                    new_width=F(after.enclose()['rows'][h]['interval'][1])-F(after.enclose()['rows'][h]['interval'][0])
                    self.assertLess(new_width,old_width)
            self.assertEqual(after.enclose()['formal_precision_cells'],0)

    def test_live_river_partial_conditional_tail_unbiased(self):
        # Enumerate the complete tail distribution using exact integer draws.
        # Synthetic river tree intentionally has >4 rows.
        for hero in (0,1):
            s=self.start(3);want,_=self.oracle(s,hero,True)
            class Capture:
                def __init__(self,draw=0):self.n=0;self.draw=draw
                def randrange(self,n):self.n=n;return self.draw
            first=Capture();r=c.integrate(self.native,self.game,s,self.policy,self.deck,hero,self.cfg,first,lambda:None)
            self.assertGreater(r.rows,0)
            self.assertLessEqual(r.rows,c.MAX_ROWS)
            if not r.remaining:
                self.assertEqual(r.terminal,want);continue
            self.assertLess(first.n,500)
            obs=[]
            for i in range(first.n):
                rng=Capture(i);r=c.integrate(self.native,self.game,s,self.policy,self.deck,hero,self.cfg,rng,lambda:None)
                sub,_=self.oracle(r.state,hero,True);obs.append(r.terminal+r.remaining*sub)
            self.assertEqual(sum(obs,F(0))/len(obs),want)
    def test_flop_no_future_card_or_policy_action_on_chance(self):
        seen=[];base=self.policy
        class Track:
            def row(self,o,average=False):
                seen.append((o.round,len(o.board)));return base.row(o,average)
        s=self.start(1)
        expected=self.oracle(s,0,True)
        r=c.integrate(self.native,self.game,s,Track(),self.deck,0,self.cfg,random.Random(17),lambda:None)
        self.assertTrue(seen);self.assertEqual(set(seen),{(1,3)})
        # Our partial traversal may leave some still-live decisions, but never
        # resolves chance beyond this flop; terminal mass is a lower bound.
        self.assertLessEqual(1-r.remaining,expected[1])
        if r.state is not None:self.assertEqual(tuple(r.state.audit()['board']),tuple(s.audit()['board']))
    def test_full_rollout_causal_and_bounded(self):
        records=[];world=old.World(0,(8,23,38,1),tuple(self.deck),42)
        for hero in (0,1):
            r=old.rollout_world_rb(self.native,self.game,self.policy,world,hero=hero,expected_digest=self.policy.policy_digest,verify_unchanged=lambda:True,budget=old.Budget(),street_counter=lambda x:records.append(x))
            self.assertTrue(-50<=r<=50)
        self.assertEqual(len(records),2)
        for record in records:
            self.assertGreater(len(record),0);self.assertLessEqual(len(record),3)
            self.assertTrue(0<=sum((v[2] for v in record),F(0))<=1)

    def test_river_terminal_call_matches_native_and_leaves_parent_unchanged(self):
        for hero in (0,1):
            s=self.start(3);before=s.audit()
            self.assertIsNone(c.terminal_call(self.native,self.game,s,self.deck,hero,self.cfg,lambda:None))
            self.assertEqual(s.audit(),before)
            # Closing check and facing a raise are both actual native settlements.
            for action in (1,4):
                s=self.start(3);s.apply_action(action);before=s.audit()
                control=clone_native(self.native,self.game,self.deck,s);control.apply_action(1)
                self.assertTrue(control.is_terminal())
                self.assertEqual(c.terminal_call(self.native,self.game,s,self.deck,hero,self.cfg,lambda:None),F(int(control.returns()[hero]),2))
                self.assertEqual(s.audit(),before)

    def test_river_credit_exact_conditional_payoff_both_owners(self):
        # No private/future-card policy dependence, full native oracle.
        class River:
            policy_digest='synthetic-river-mixed'
            def row(self,o,average=False):
                if o.round==3 and o.history[-1][0]==3 and o.price==0:
                    return [F(2,3) if a==1 else F(1,3) if a==4 else F(0) for a in o.actions]
                if o.round==3 and o.price:
                    return [F(1,4) if a==0 else F(3,4) if a==1 else F(0) for a in o.actions]
                return [F(int(a==1)) for a in o.actions]
        p=River();self.policy=p
        for hero in (0,1):
            exact,_=self.oracle(self.start(3),hero,True)
            for tape in range(8):
                records=[];world=old.World(0,(8,23,38,1),tuple(self.deck),tape)
                got=old.rollout_world_rb(self.native,self.game,p,world,hero=hero,expected_digest=p.policy_digest,
                    verify_unchanged=lambda:True,budget=old.Budget(),street_counter=records.append,river_credit=True)
                self.assertEqual(got,exact)
                self.assertEqual(records,[((1,1,F(2,3),False),)])

    def test_river_stats_reject_legacy_expansion_and_unconditional_credit(self):
        x=c.empty_stats()
        self.assertTrue(c.checked_river_stats(x,8192))
        x.update(draws=1,street_splits=1,expanded_rows=1,native_edges=1,conditional_mass_grid_lower_sum=c.GRID//2)
        self.assertTrue(c.checked_river_stats(x,1))
        for field in ('street_splits','expanded_rows','native_edges','closed_streets'):
            with self.subTest(field=field),self.assertRaises(ValueError):
                c.checked_river_stats(dict(x,**{field:x[field]+1}),1)
        self.assertNotEqual(c.river_manifest(),c.manifest())

if __name__=='__main__':unittest.main()
