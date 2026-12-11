"""New diagnostic fixtures only; no old Jam/Fold cells, learning or assets."""
import os,unittest
from unittest.mock import patch
import numpy as np
from gto.qualification.build import load
from gto.native.training import NativeGame
from gto.qualification.multiplayer_scope import OfflineProfile
from gto.qualification import multiplayer_eval_contract as e
from gto.qualification.multiplayer_joint import Joint,expanded_decks

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):_,cls.native=load(os.environ['QUALIFICATION_BUILD'])
    def profile(self,g,provider=None,pin='a'):
        return OfflineProfile(g,provider or (lambda o:{1:1.}),players=g.num_players(),provider_digest=pin*64)
    def test_two_through_nine_seats_full52_pairing_and_own_public_only(self):
        for n in range(2,10):
            g=NativeGame([12]*n);seen=set()
            def p(o):
                seen.add(o.actor);self.assertEqual(len(o.own),2)
                self.assertEqual(len(o.board),(0,3,4,5)[o.round])
                self.assertEqual(len(set(o.own+o.board)),2+len(o.board))
                self.assertFalse(hasattr(o,'holes'));self.assertFalse(hasattr(o,'deck'))
                self.assertFalse(hasattr(o,'future'));return {1:1.}
            base=self.profile(g,p);checks=[]
            r=e.evaluate(self.native,g,base,{0:base,n-1:base},worlds=2,seed=17,verify_unchanged=lambda:checks.append(1))
            self.assertEqual(seen,set(range(n)));self.assertEqual(r['completed_worlds'],2)
            self.assertEqual(r['native_replays'],6);self.assertEqual([x['fixed_attack_gain_bb'] for x in r['results']],[0,0])
            for x in r['results']:self.assertLessEqual(x['family_confidence_interval_bb'][0],0);self.assertGreaterEqual(x['family_confidence_interval_bb'][1],0)
            self.assertEqual(len(checks),4);self.assertIsNone(r['full_native_BR_upper']);self.assertEqual(r['learning_updates'],0)
    def test_all_others_stay_base_and_rng_reproducible_unequal_ante_rake(self):
        for n in (3,6,9):
            g=NativeGame([10,6,2]+[10]*(n-3),bba=2,rake_num=1,rake_den=10)
            base=self.profile(g);seen=[]
            def attack(o):seen.append(o.actor);return {max(o.actions):1.}
            a=self.profile(g,attack,'b')
            args=dict(worlds=3,seed=814,verify_unchanged=lambda:None)
            r=e.evaluate(self.native,g,base,{1:a},**args);s=e.evaluate(self.native,g,base,{1:a},**args)
            self.assertEqual(set(seen),{1});self.assertEqual(r['deck_seed_sha256'],s['deck_seed_sha256'])
            self.assertEqual(r['results'],s['results']);self.assertEqual(r['identity_sha256'],s['identity_sha256'])
            self.assertIsNone(r['full_native_NashConv_upper']);self.assertFalse(r['ordinary_registry_admission'])
    def test_missing_or_invalid_provider_fails_not_fold_prior(self):
        g=NativeGame([10]*3);base=self.profile(g)
        for p in (lambda o:None,lambda o:{999:1.}):
            with self.assertRaises(ValueError):e.evaluate(self.native,g,base,{0:self.profile(g,p,'b')},worlds=1,seed=4,verify_unchanged=lambda:None)
    def test_contract_and_mutation_guard(self):
        g=NativeGame([10]*3);base=self.profile(g)
        for kwargs in (dict(worlds=0),dict(seed=True),dict(alpha=0),dict(max_seconds=0),dict(verify_unchanged=None)):
            args=dict(worlds=1,seed=1,verify_unchanged=lambda:None);args.update(kwargs)
            with self.assertRaises(ValueError):e.evaluate(self.native,g,base,{0:base},**args)
        with self.assertRaises(ValueError):e.evaluate(self.native,NativeGame([12]*3),base,{0:base},worlds=1,seed=1,verify_unchanged=lambda:None)
        def guard():raise RuntimeError('array/RNG verification rejected')
        with self.assertRaisesRegex(RuntimeError,'array/RNG'):e.evaluate(self.native,g,base,{0:base},worlds=1,seed=1,verify_unchanged=guard)
    def test_resource_stop_discards_partial_pair_and_never_claims_fixed_ci(self):
        g=NativeGame([10]*3);base=self.profile(g)
        # start0, loop0, before attacker2 -> whole pair is excluded.
        with patch.object(e.time,'monotonic',side_effect=[0,0,2,2]):
            r=e.evaluate(self.native,g,base,{0:base},worlds=2,seed=3,verify_unchanged=lambda:None,max_seconds=1)
        self.assertEqual(r['native_replays'],1);self.assertEqual(r['completed_worlds'],0)
        self.assertEqual(r['status'],'RESOURCE_STOP_PILOT_NO_CI')
        self.assertIsNone(r['results'][0]['family_confidence_interval_bb']);self.assertIsNone(r['results'][0]['fixed_attack_gain_bb'])
    def test_finite_independent_path_br_all_seats_without_training(self):
        q=Joint(self.native,NativeGame([8,6,4]),expanded_decks(3),[.25]*4,max_nodes=5000,action_scope='preflop')
        pi=q.policy();checks=[];r=e.finite_oracle(q,pi,verify_unchanged=lambda:checks.append(q.t))
        np.testing.assert_allclose(r['finite_EV_bb'],q.weights@q.values(pi)[0],atol=1e-12)
        for p in range(3):self.assertAlmostEqual(r['finite_BR_bb'][p],q.br(pi,p),places=12)
        self.assertEqual(checks,[0,0]);self.assertIsNone(r['full_native_BR_upper'])
        with self.assertRaises(ValueError):e.finite_oracle(q,pi,verify_unchanged=lambda:None,max_terminal_paths=1)
        bad=pi.copy();key=next(iter(pi));bad[key]=np.zeros_like(pi[key])
        with self.assertRaises(ValueError):e.finite_oracle(q,bad,verify_unchanged=lambda:None)

if __name__=='__main__':unittest.main()
