"""Synthetic/native-rank equivalence only; no protected snapshots or new evaluation."""
import os,random,unittest
from collections import OrderedDict
from fractions import Fraction as F
from types import SimpleNamespace
from unittest.mock import patch
from gto.native.training import NativeGame
from gto.qualification.build import load
from gto.qualification import nut_completion
from . import river_rank_recovery as fast


class CountedNative:
    def __init__(self,native):self.native=native;self.calls=0;self.__file__=native.__file__
    def rank7(self,cards):self.calls+=1;return self.native.rank7(cards)


class Base:
    policy_digest='synthetic-river-recovery'
    def row(self,o,average=False):return [1/len(o.actions)]*len(o.actions)


class RiverRankRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):_,cls.native=load(os.environ.get('QUALIFICATION_BUILD','/tmp/native-qualification'))

    def setUp(self):
        self.counted=CountedNative(self.native)
        self.original=nut_completion.Policy(Base(),NativeGame([100,100]),native=self.counted)
        self.view=fast.bind(self.counted,self.original)

    def test_identical_native_extrema_and_strict_early_exit(self):
        # Explicit shared-board tie, unbeatable flush, weak hand, then many
        # physical random boards. Same native rank function in both paths.
        worlds=[((0,5),(32,36,40,44,48)),((44,48),(32,36,40,1,6)),((0,5),(10,20,30,40,50))]
        rng=random.Random(917000)
        for _ in range(128):
            c=rng.sample(range(52),7);worlds.append((tuple(c[:2]),tuple(c[2:])))
        results=set();oldcalls=newcalls=0
        for own,board in worlds:
            self.counted.calls=0;expected=self.original.minimum_equity(own,board);oldcalls+=self.counted.calls
            self.counted.calls=0;actual=self.view.minimum_equity(own,board);newcalls+=self.counted.calls
            results.add(actual);self.assertEqual(actual,expected,(own,board))
            self.assertLessEqual(self.counted.calls,991)
        self.assertEqual(results,{F(0),F(1,2),F(1)})
        self.assertLess(newcalls,oldcalls//2)
        self.assertEqual(self.view.policy_digest,self.original.policy_digest)
        self.assertIs(self.view.base,self.original.base)
        self.assertIsNot(self.view.cache,self.original.cache)
        self.assertLessEqual(len(self.view._river_memo),fast.CACHE_LIMIT)

    def observation(self,own,board,*,round=3,actions=(0,1)):
        return SimpleNamespace(own=own,board=board,round=round,actions=actions,live=(60,100),street=(10,50),remaining=(40,0),dead=(0,0),folded=(False,False),actor=0,price=50)

    def test_same_policy_rows_and_nonriver_fallback(self):
        cases=[self.observation((0,5),(32,36,40,44,48)),self.observation((44,48),(32,36,40,1,6)),self.observation((0,5),(10,20,30,40,50)),self.observation((0,5),(10,20,30),round=1,actions=(0,1,8)),self.observation((0,5),(),round=0,actions=(0,1,8))]
        digest=self.original.policy_digest
        for o in cases:self.assertEqual(self.original.row(o,True),self.view.row(o,True))
        self.assertEqual(digest,self.view.policy_digest)
        self.assertNotIn('_river_memo',vars(self.original))

    def test_same_world_native_rb_rollouts_rfi_and_threebet(self):
        from . import residual_rollout as rb
        from .test_residual_rollout import Rollout
        class RiverJam(Base):
            def row(self,o,average=False):
                if o.round==3 and max(o.actions)>1 and all(o.remaining):
                    return [float(a==max(o.actions)) for a in o.actions]
                if o.round==3 and 0 in o.actions:return [.25 if a==0 else .75 if a==1 else 0. for a in o.actions]
                return [float(a==1) for a in o.actions]
        Rollout.native=self.native
        rng=random.Random(57102)
        for prefix in ((8,1),(8,23,1)):
            game=NativeGame([100,100]);original=nut_completion.Policy(RiverJam(),game,native=self.native)
            view=fast.bind(self.native,original)
            prepared=Rollout().prepared(original,prefix=prefix)
            budget_a=rb.Budget(max_paths=48,seconds=30);budget_b=rb.Budget(max_paths=48,seconds=30)
            for _ in range(48):
                world=rb.sample_world(prepared.mixture,prepared.hero,rng)
                common=dict(hero=prepared.hero,expected_digest=original.policy_digest,verify_unchanged=lambda:True)
                a=rb.rollout_world_rb(self.native,game,original,world,budget=budget_a,**common)
                b=rb.rollout_world_rb(self.native,game,view,world,budget=budget_b,**common)
                self.assertEqual(a,b)
            self.assertEqual((budget_a.started,budget_b.started),(48,48))

    def test_intermediate_look_fits_without_relaxing_reserve_or_family(self):
        from . import estimator_plan as e,residual_pipeline as pipeline,residual_confidence as confidence
        old=e.look_manifest(e.PAIR_RIVER)['vs_open3'];new=e.look_manifest(e.PAIR_FAST_RIVER)['vs_open3']
        self.assertEqual((old[0],old[1],new[0],new[1],new[-1]),(1024,3072,1024,2048,8192))
        # 9s for 1024 draws, 30s left: original 2048 increment needs 36s,
        # new 1024 increment needs 18s. The hard budget is unmodified.
        self.assertFalse(pipeline.next_look_fits(39,9,9,1024,old[1]-old[0]))
        self.assertTrue(pipeline.next_look_fits(39,9,9,1024,new[1]-new[0]))
        r=confidence.enclose([0]*2048,support=(-50,50),terminal_contribution=0,residual_mass=1,family_delta=F(1,1000),family_cells=24,looks=new)
        self.assertEqual(F(r['local_delta']),F(1,1000*24*len(new)))
        with self.assertRaises(ValueError):confidence.enclose([0]*2048,support=(-50,50),terminal_contribution=0,residual_mass=1,family_delta=F(1,1000),family_cells=24,looks=old)

    def test_cache_is_private_bounded_and_does_not_consume_ranking_twice(self):
        own,board=(0,5),(10,20,30,40,50)
        self.view.minimum_equity(own,board);calls=self.counted.calls
        self.view.minimum_equity(tuple(reversed(own)),board)
        self.assertEqual(self.counted.calls,calls)
        self.assertEqual(self.original.cache,OrderedDict())

    def test_invalid_cards_and_substitution_fail_closed(self):
        for own,board in (((0,0),(1,2,3,4,5)),((0,1),(1,2,3,4,5)),((0,52),(1,2,3,4,5))):
            with self.assertRaises(ValueError):self.view.minimum_equity(own,board)
        with self.assertRaises(ValueError):fast.bind(self.native,self.original)
        with self.assertRaises(ValueError):fast.bind(self.counted,self.view)
        with patch.object(fast,'PROVIDER_SHA','0'*64),self.assertRaises(ValueError):fast.bind(self.counted,self.original)
        self.original.minimum_equity=lambda *a:F(1)
        with self.assertRaises(ValueError):fast.bind(self.counted,self.original)

if __name__=='__main__':unittest.main()
