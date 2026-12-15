"""Only new synthetic policy/mixture: no protected snapshot or old evaluations."""
import random,unittest
from fractions import Fraction as F
from unittest.mock import patch
from gto.qualification.residual_eval import test_residual_rollout as fixtures
from gto.qualification.residual_eval.nonfold_prepared import PreparedNonfold,ESTIMATOR
from gto.qualification.residual_eval.residual_pipeline import evaluate
from gto.qualification.residual_eval.residual_rollout import Budget,sample_world,rollout_world

class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):fixtures.Rollout.setUpClass()
    def prepared(self,policy=None,**kwargs):
        with patch.object(fixtures,'Prepared',lambda *a,**k:PreparedNonfold(*a,**dict(k,**kwargs))):
            return fixtures.Rollout().prepared(policy or fixtures.CheckCall())
    def test_existing_mixture_to_postflop_native_to_confidence(self):
        def run():
            q=self.prepared()
            return evaluate(q,seed=701,looks=(4,8),family_delta=F(1,1000),family_cells=1,
                half_width_goal=F(1,20),budget=Budget(max_paths=8,seconds=5,max_RSS_bytes=512*1024**2),estimator=ESTIMATOR)
        a,b=run(),run()
        self.assertEqual(a['plan']['estimator'],ESTIMATOR)
        self.assertEqual(a['sample_stream_SHA'],b['sample_stream_SHA'])
        self.assertEqual(a['result'],b['result']);self.assertEqual(a['samples'],8)
        self.assertIn('normalized_sample_variance',a['result'])
        self.assertEqual(a['formal_precision_cells'],0);self.assertIsNone(a['full_native_BR_upper'])
        self.assertFalse(a['formal_pass'])
    def test_sampled_world_has_same_checkcall_cashflow_and_rng_rollback(self):
        q=self.prepared();world=sample_world(q.mixture,q.hero,random.Random(77))
        exact=rollout_world(q.native,q.game,q.policy,world,hero=q.hero,expected_digest=q.digest,
            verify_unchanged=lambda:True,budget=Budget())
        self.assertEqual(q.draw(random.Random(77),budget=Budget()),exact)
        rng=random.Random(88);before=rng.getstate();q.verify=lambda:False
        with self.assertRaises(ValueError):q.draw(rng,budget=Budget())
        self.assertEqual(rng.getstate(),before)
        q=self.prepared();budget=Budget();budget.deadline=0
        with self.assertRaises(TimeoutError):q.draw(random.Random(1),budget=budget)
        with self.assertRaises(ValueError):evaluate(q,seed=1,looks=(4,),family_delta=F(1,10),family_cells=1,
            half_width_goal=F(1,20),budget=Budget(),estimator='fold-rb-v1')

    def test_fixed_world_postflop_variance_against_existing_fold_rb(self):
        import time
        from gto.qualification.residual_eval import residual_rollout as old
        from gto.qualification.residual_eval.nonfold_expectation import integrate
        class Mix:
            policy_digest='synthetic-first-flop-two-actions'
            def row(self,o,average=False):
                if o.round==1 and len(o.history)==2:
                    bet=min(a for a in o.actions if a>1)
                    return [F(1,2) if a in (1,bet) else F(0) for a in o.actions]
                return [F(int(a==1)) for a in o.actions]
        q=self.prepared(Mix());first=[48,49,0,1,8,21,30,39,44]
        deck=tuple(first+[c for c in range(52) if c not in first]);a=[];b=[]
        cpu=time.process_time()
        for tape in range(64):
            world=old.World(0,(9,1),deck,tape)
            a.append(old.rollout_world_rb(q.native,q.game,q.policy,world,hero=0,expected_digest=q.digest,
                verify_unchanged=lambda:True,budget=Budget()))
        raw_cpu=time.process_time()-cpu;cpu=time.process_time()
        for tape in range(64):
            result=integrate(q.native,q.game,q.policy,deck,(9,1),hero=0,tape=tape,
                expected_digest=q.digest,check=lambda:True)
            b.append(F(result['expectation_chips'])/2)
        integrated_cpu=time.process_time()-cpu
        mean=sum(a,F(0))/len(a);variance=sum((x-mean)**2 for x in a)/(len(a)-1)
        self.assertGreater(variance,0);self.assertEqual(len(set(b)),1)
        self.assertEqual(b[0],(min(a)+max(a))/2)
        print('SYNTHETIC_FIXED_WORLD_ONLY',dict(samples=64,baseline_variance_BB2=str(variance),
            integrated_action_variance_BB2='0',baseline_CPU=raw_cpu,integrated_CPU=integrated_cpu),flush=True)

    def test_prepared_integration_keeps_later_fold_rao_blackwellization(self):
        from gto.qualification.residual_eval import residual_rollout as old
        class LaterFold:
            policy_digest='synthetic-nonfold-plus-later-fold'
            def row(self,o,average=False):
                if o.round==1 and len(o.history)==2:
                    bet=min(a for a in o.actions if a>1)
                    return [F(1,2) if a in (1,bet) else F(0) for a in o.actions]
                if 0 in o.actions:return [F(1,2) if a in (0,1) else F(0) for a in o.actions]
                return [F(int(a==1)) for a in o.actions]
        q=self.prepared(LaterFold());first=[48,49,0,1,8,21,30,39,44]
        deck=tuple(first+[c for c in range(52) if c not in first]);values=[]
        for tape in range(16):
            w=old.World(0,(9,1),deck,tape)
            with patch.object(old,'sample_world',return_value=w):values.append(q.draw(random.Random(77),budget=Budget()))
        self.assertEqual(len(set(values)),1)
        from gto.qualification.multiplayer_joint import observation,clone_native
        def exact(s):
            while s.is_chance_node() and not s.is_terminal():s.apply_action(deck[4+len(s.audit()['board'])])
            if s.is_terminal():return F(int(s.returns()[0]),2)
            o=observation(s);value=F(0)
            for a,p in zip(o.actions,q.policy.row(o,True)):
                if p:
                    child=clone_native(q.native,q.game,deck,s);child.apply_action(a);value+=p*exact(child)
            return value
        oracle=exact(old.base.prepare_state(q.native,q.game,deck,(9,1)))
        self.assertEqual(values[0],oracle)
        # Hero faces the bet: fold=-7chips, call=+9chips; check branch=+7.
        self.assertEqual(values[0],F(2))
