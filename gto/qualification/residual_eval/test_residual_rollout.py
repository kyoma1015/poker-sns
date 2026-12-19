import hashlib,random,unittest
from pathlib import Path
from fractions import Fraction as F
from types import SimpleNamespace
from gto.qualification.build import load
from gto.qualification.nonterminal_ev import Leaf
from gto.qualification import nonterminal_ev as decomposition_source
from gto.native.training import NativeGame
from gto.qualification.multiplayer_scope import checked_config
from gto.qualification.residual_eval.residual_rollout import Prepared,Budget,sample_world,rollout_world

class CheckCall:
    policy_digest='synthetic-checkcall'
    def __init__(self):self.seen=[]
    def row(self,o,average=False):
        self.seen.append(o)
        assert len(o.own)==2 and len(o.board)==(0,3,4,5)[o.round]
        assert not hasattr(o,'holes') and not hasattr(o,'opponent')
        assert not set(o.own)&set(o.board)
        assert 1 in o.actions
        return [F(int(a==1)) for a in o.actions]

class JamFold(CheckCall):
    def row(self,o,average=False):
        super().row(o,average)
        action=max(o.actions) if o.actor==0 else (0 if 0 in o.actions else 1)
        return [F(int(a==action)) for a in o.actions]

class Rollout(unittest.TestCase):

    def test_deep_path_budget_remains_explicitly_bounded(self):
        b=Budget(max_paths=8192,seconds=60.)
        self.assertEqual(b.max_paths,8192)
        for n in (8193,0):
            with self.assertRaises(ValueError):Budget(max_paths=n)
        with self.assertRaises(ValueError):Budget(max_paths=8192,seconds=61.)
    @classmethod
    def setUpClass(cls):_,cls.native=load(__import__('os').environ.get('QUALIFICATION_BUILD','/tmp/native-qualification'))
    def prepared(self,policy,hero=0,prefix=(9,1),declared_support='default'):
        game=NativeGame([100,100]);own=(48,49) if hero==0 else (44,45);opp=(44,45) if hero==0 else (48,49)
        q=SimpleNamespace(digest=policy.policy_digest,hero=hero,bb=2,support=(F(-50),F(50)),target='actual',groups={'fixture':[own]},pairs=(opp,),
            leaves=[Leaf(0,prefix,{own:F(1)},(F(1),),'postflop_continuation')],den={'fixture':F(1)},terminal={'fixture':F(0)},terminal_mass={'fixture':F(0)},
            identity=dict(source_SHA=hashlib.sha256(Path(decomposition_source.__file__).read_bytes()).hexdigest(),game=checked_config(game),native_SHA=hashlib.sha256(Path(self.native.__file__).read_bytes()).hexdigest()))
        if declared_support is None:del q.support
        elif declared_support!='default':q.support=declared_support
        return Prepared(self.native,game,policy,q,'fixture',expected_digest=policy.policy_digest,verify_unchanged=lambda:True)

    def test_turn_runout_sampling_is_integrated_in_fold_rb(self):
        from gto.qualification.residual_eval import residual_rollout as rb,forced_runout
        class TurnJam(CheckCall):
            def row(self,o,average=False):
                super().row(o,average)
                a=max(o.actions) if o.round==2 and o.actor==1 else 1
                return [F(int(x==a)) for x in o.actions]
        policy=TurnJam();p=self.prepared(policy)
        world=rb.sample_world(p.mixture,p.hero,random.Random(317));seen=[]
        value=rb.rollout_world_rb(self.native,p.game,policy,world,hero=p.hero,expected_digest=p.digest,verify_unchanged=lambda:True,budget=Budget(seconds=20),max_runouts=44,runout_counter=seen.append)
        self.assertEqual(seen,[4])
        s=rb.base.prepare_state(self.native,p.game,world.deck,world.prefix)
        while not s.is_terminal() and not (s.is_chance_node() and len(s.audit()['board'])==4 and sum(x>0 for x in s.audit()['remaining'])<2):
            if s.is_chance_node():s.apply_action(world.deck[4+len(s.audit()['board'])])
            else:
                from gto.qualification.multiplayer_joint import observation
                o=observation(s);row=policy.row(o,True);s.apply_action(o.actions[row.index(F(1))])
        self.assertFalse(s.is_terminal())
        expected=forced_runout.value(self.native,s,world.deck[:4],hero=p.hero,stacks=(100,100),bb=2,max_runouts=44,check=lambda:True)
        self.assertEqual(value,expected)

    def test_card_removal_causal_observation_reproducibility_and_zero_sum(self):
        p0,p1=CheckCall(),CheckCall();a,b=self.prepared(p0,0),self.prepared(p1,1)
        ra,rb=random.Random(13),random.Random(13);wa=sample_world(a.mixture,0,ra);wb=sample_world(b.mixture,1,rb)
        self.assertEqual(wa.deck,wb.deck);self.assertEqual(wa.tape,wb.tape)
        self.assertEqual(len(set(wa.deck)),52)
        v0=rollout_world(self.native,a.game,p0,wa,hero=0,expected_digest=a.digest,verify_unchanged=lambda:True,budget=Budget())
        v1=rollout_world(self.native,b.game,p1,wb,hero=1,expected_digest=b.digest,verify_unchanged=lambda:True,budget=Budget())
        self.assertEqual(v0+v1,0)
        self.assertEqual(a.draw(random.Random(13),budget=Budget()),v0)
        self.assertTrue(any(o.round==3 for o in p0.seen))
        self.assertTrue(all(set(o.board)<=set(wa.deck[4:9]) for o in p0.seen))

    def test_fold_is_net_matched_pot_and_short_allin_is_legal(self):
        p=JamFold();a=self.prepared(p)
        self.assertEqual(a.draw(random.Random(29),budget=Budget()),F(7,2)) # net opponent7chips, not gross pot
        p=CheckCall();short=self.prepared(p,prefix=(101,102)) #49.5BB open ->50BB short raise ->call
        value=short.draw(random.Random(31),budget=Budget())
        self.assertIn(value,(F(-50),F(0),F(50)))
        self.assertTrue(any(o.round==0 and set(o.actions)=={0,1} for o in p.seen))

    def test_mixture_guard_can_abort_before_native_path_and_restore_MC_rng(self):
        p=CheckCall();a=self.prepared(p);budget=Budget();calls=[]
        def stop():
            calls.append(1)
            if len(calls)>=3:raise TimeoutError('private draw fixture deadline')
        budget.check=stop;rng=random.Random(3);before=rng.getstate()
        with self.assertRaises(TimeoutError):a.draw(rng,budget=budget)
        self.assertEqual(budget.started,0);self.assertFalse(p.seen);self.assertEqual(rng.getstate(),before)

    def test_support_is_derived_not_trusted_from_decomposition(self):
        self.assertEqual(self.prepared(CheckCall(),declared_support=None).support,(F(-50),F(50)))
        self.assertEqual(self.prepared(CheckCall(),declared_support=(F(-1),F(1))).support,(F(-50),F(50)))
        with self.assertRaisesRegex(ValueError,'outside native ledger'):
            self.prepared(CheckCall(),declared_support=(F(-51),F(50)))

    def test_invalid_witness_and_path_or_memory_budget_are_not_partial_EV(self):
        p=CheckCall();a=self.prepared(p);budget=Budget(max_paths=1)
        a.draw(random.Random(2),budget=budget)
        with self.assertRaisesRegex(ValueError,'exhausted'):a.draw(random.Random(3),budget=budget)
        with self.assertRaises(MemoryError):a.draw(random.Random(1),budget=Budget(max_RSS_bytes=1))
        expired=Budget();expired.deadline=0
        with self.assertRaises(TimeoutError):a.draw(random.Random(1),budget=expired)
        a.verify=lambda:False
        rng=random.Random(1);before=rng.getstate()
        with self.assertRaisesRegex(ValueError,'witness'):a.draw(rng,budget=Budget())
        self.assertEqual(rng.getstate(),before)
        p=CheckCall();a=self.prepared(p);p.policy_digest='changed'
        with self.assertRaisesRegex(ValueError,'witness'):a.draw(random.Random(1),budget=Budget())


class Batch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):_,cls.native=load(__import__('os').environ.get('QUALIFICATION_BUILD','/tmp/native-qualification'))
    prepared=Rollout.prepared
    def test_full_witness_calls_are_constant_per_successful_batch(self):
        p=CheckCall();a=self.prepared(p);calls=[]
        a.verify=lambda:(calls.append('full') or True)
        with a.batch():
            budget=Budget(max_paths=3)
            values=[a.draw(random.Random(i),budget=budget) for i in range(3)]
        self.assertEqual(len(values),3);self.assertEqual(len(calls),2)
        self.assertGreater(len(p.seen),len(calls))
        self.assertIsNone(a._batch_owner)
        before=len(calls);a.draw(random.Random(41),budget=Budget())
        self.assertGreater(len(calls)-before,2) # legacy/default full verification retained

    def test_digest_mutation_is_detected_at_decision_and_exit_is_verified(self):
        class Mutate(CheckCall):
            def row(self,o,average=False):
                value=super().row(o,average);self.policy_digest='changed';return value
        p=Mutate();a=self.prepared(p);calls=[];a.verify=lambda:(calls.append('full') or True)
        with self.assertRaisesRegex(ValueError,'witness'):
            with a.batch():a.draw(random.Random(11),budget=Budget())
        self.assertEqual(len(p.seen),1);self.assertEqual(len(calls),2)
        self.assertIsNone(a._batch_owner)

    def test_exception_and_stable_digest_mutation_still_full_verify_in_finally(self):
        p=CheckCall();a=self.prepared(p);calls=[];state=[0]
        a.verify=lambda:(calls.append('full') or state[0]==0)
        with self.assertRaisesRegex(RuntimeError,'fixture'):
            with a.batch():raise RuntimeError('fixture exception')
        self.assertEqual(len(calls),2)
        calls.clear()
        with self.assertRaisesRegex(ValueError,'witness'):
            with a.batch():
                a.draw(random.Random(9),budget=Budget());state[0]=1
        self.assertEqual(len(calls),2);self.assertIsNone(a._batch_owner)

if __name__=='__main__':unittest.main()
