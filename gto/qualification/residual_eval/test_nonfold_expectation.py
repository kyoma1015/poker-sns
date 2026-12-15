import os,unittest,time
from fractions import Fraction as F
from gto.qualification.residual_eval.nonfold_expectation import integrate
from gto.qualification import frozen_all_action_ev as base

class Synthetic:
    policy_digest='new-native-nonfold-fixture'
    def row(self,o,average=False):
        assert not hasattr(o,'holes')
        if not o.history:return [F(1,2) if a in (1,max(o.actions)) else F(0) for a in o.actions]
        selected=0 if 0 in o.actions and o.price>o.street[o.actor] else 1
        return [F(int(a==selected)) for a in o.actions]

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native fixture required')
class NonFold(unittest.TestCase):
    def test_native_complete_branch_expectation_and_variance(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([4,4]);p=Synthetic()
        first=[0,1,48,49,8,21,30,39,44];deck=first+[c for c in range(52) if c not in first]
        state=base.prepare_state(native,game,deck,());actions=[a for a in state.legal_actions() if a!=0]
        tick=time.process_time();values=[base.action_value(native,game,p,deck,(),a,0,123) for a in actions];rawCPU=time.process_time()-tick
        tick=time.process_time();r=integrate(native,game,p,deck,(),hero=0,tape=123,expected_digest=p.policy_digest,check=lambda:True);cpu=time.process_time()-tick
        mean=sum(map(F,values))/len(values);variance=sum((F(v)-mean)**2 for v in values)/len(values)
        self.assertEqual(F(r['conditional_chips']),mean);self.assertGreater(variance,0)
        self.assertEqual(r['formal_precision_cells'],0)
        with self.assertRaises(ValueError):integrate(native,game,p,deck,(),hero=0,tape=123,expected_digest=p.policy_digest,check=lambda:False)
        print('SYNTHETIC_NONFOLD',dict(mean=str(mean),sample_action_variance=str(variance),integrated_action_variance='0',two_branch_CPU=rawCPU,integrated_CPU=cpu),flush=True)

    def test_turn_river_chance_replay_and_mutation_limits(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.multiplayer_joint import observation,clone_native
        _,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([8,8])
        first=[0,1,48,49,8,21,30,39,44];deck=first+[c for c in range(52) if c not in first]
        class P:
            policy_digest='new-turn-river-fixture'
            def row(self,o,average=False):
                assert not hasattr(o,'holes') and len(o.board)==(0,3,4,5)[o.round]
                if o.round==self.target and o.actor==0 and o.price==0:
                    bet=min(a for a in o.actions if a>1)
                    return [F(1,2) if a in (1,bet) else F(0) for a in o.actions]
                return [F(int(a==1)) for a in o.actions]
        for prefix in ([1]*5,[1]*7):
            p=P();p.target=2 if len(prefix)==5 else 3;s=native.NativeState(game)
            for c in deck[:4]:s.apply_action(c)
            for a in prefix:
                while s.is_chance_node():s.apply_action(deck[4+len(s.audit()['board'])])
                s.apply_action(a)
            while s.is_chance_node():s.apply_action(deck[4+len(s.audit()['board'])])
            o=observation(s);row=p.row(o);expected=F(0)
            # Enumerate the complete small future strategy tree independently.
            def exact(t):
                if t.is_terminal():return F(t.returns()[0])
                if t.is_chance_node():t.apply_action(deck[4+len(t.audit()['board'])]);return exact(t)
                obs=observation(t);v=F(0)
                for a,w in zip(obs.actions,p.row(obs)):
                    if w:
                        u=clone_native(native,game,deck,t);u.apply_action(a);v+=w*exact(u)
                return v
            expected=exact(clone_native(native,game,deck,s))
            r=integrate(native,game,p,deck,prefix,hero=0,tape=12,expected_digest=p.policy_digest,check=lambda:True)
            self.assertEqual(F(r['conditional_chips']),expected)
            with self.assertRaises(TimeoutError):integrate(native,game,p,deck,prefix,hero=0,tape=12,expected_digest=p.policy_digest,check=lambda:True,max_steps=1)
            with self.assertRaises(ValueError):integrate(native,game,p,deck,prefix,hero=0,tape=12,expected_digest=p.policy_digest,check=lambda:True,max_branches=1)
        p=P();p.target=3
        def mutate():p.policy_digest='changed';return True
        with self.assertRaises(ValueError):integrate(native,game,p,deck,[1]*7,hero=0,tape=1,expected_digest='new-turn-river-fixture',check=mutate)

    def test_pure_fold_and_invalid_world_are_not_fabricated_nonfold_values(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([4,4])
        class Fold:
            policy_digest='synthetic-pure-fold'
            def row(self,o,average=False):return [F(int(a==(0 if 0 in o.actions else 1))) for a in o.actions]
        p=Fold();deck=list(range(52))
        r=integrate(native,game,p,deck,(),hero=0,tape=0,expected_digest=p.policy_digest,check=lambda:True)
        self.assertIsNone(r['conditional_chips']);self.assertEqual(r['nonfold_mass'],'0');self.assertEqual(r['expectation_chips'],'-1')
        for bad in (dict(hero=True,tape=0),dict(hero=0,tape=True)):
            with self.assertRaises(ValueError):integrate(native,game,p,deck,(),expected_digest=p.policy_digest,check=lambda:True,**bad)

    def test_native_wide_action_tail_expectation_exact(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([100,100]);deck=list(range(52))
        class Uniform:
            policy_digest='wide-native-branch-fixture'
            def row(self,o,average=False):
                n=sum(a!=0 for a in o.actions)
                return [F(1,n) if a!=0 else F(0) for a in o.actions]
        class Draw:
            def __init__(self,x):self.x=x
            def randrange(self,n):
                self.n=n
                return self.x
        policy=Uniform()
        actions=sorted(a for a in base.prepare_state(native,game,deck,()).legal_actions() if a!=0)
        self.assertGreater(len(actions),8)
        seen=[]
        def value(a,obs):
            seen.append(a)
            return F(a%11-5)
        def run(x):
            rng=Draw(x);seen.clear()
            result=integrate(native,game,policy,deck,(),hero=0,tape=0,expected_digest=policy.policy_digest,
                check=lambda:True,continuation_chips=value,tail_rng=rng)
            self.assertEqual(len(seen),8)
            self.assertEqual(seen[:7],actions[:7])
            self.assertEqual(F(result['nonfold_mass']),1)
            return F(result['expectation_chips']),rng.n
        first,n=run(0)
        values=[first]+[run(x)[0] for x in range(1,n)]
        self.assertEqual(sum(values)/n,sum(F(a%11-5) for a in actions)/len(actions))
