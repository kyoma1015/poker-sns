import hashlib,json,os,random,tempfile,unittest
from pathlib import Path
from fractions import Fraction as F
from gto.qualification import frozen_original_eval as offline, frozen_native_br as b

class OfflineInputGate(unittest.TestCase):
    def test_missing_and_modified_assets_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaisesRegex(ValueError,'pinned asset identity'):
                offline.select_inputs(t,17120101)
            p=Path(t)/'fixture';p.write_bytes(b'correct')
            pin=hashlib.sha256(b'correct').hexdigest()
            self.assertEqual(offline.verified_file(t,'fixture',7,pin),p)
            p.write_bytes(b'tamper!')
            with self.assertRaises(ValueError):offline.verified_file(t,'fixture',7,pin)
            with self.assertRaises(ValueError):offline.verified_file(t,'../fixture',7,pin)
    def test_credentials_fail_before_asset_access(self):
        from unittest.mock import patch
        with patch.dict(os.environ,{'GH_TOKEN':'test-not-a-credential'}):
            with self.assertRaisesRegex(ValueError,'credential-free'):
                offline.restore_and_evaluate('/no-files',17120101,context='rfi',labels=['AA'],n=2,max_paths=200)

class Uniform:
    policy_digest='fresh-independent-uniform-test'
    def row(self,o,average=False):return [1/len(o.actions)]*len(o.actions)

class NativeBound(unittest.TestCase):
    def test_exact_native_single_deal_oracle_and_conservative_cut(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.multiplayer_joint import Joint
        from gto.qualification.clairvoyant_deal_dp import deal_upper
        _,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([4,4]);p=Uniform()
        rng=random.Random(92120261215)
        for _ in range(3):
            deck=rng.sample(range(52),52)
            q=Joint(native,game,[deck],[1.],max_nodes=5000,max_seconds=10,action_scope='native')
            for owner in (0,1):
                expected=deal_upper(q,owner,{})
                l,u,c=b.upper_deal(native,game,p,deck,owner,depth=12,max_nodes=5000)
                self.assertEqual((l,u),(expected,expected));self.assertEqual(c['cuts'],0)
                l2,u2,c2=b.upper_deal(native,game,p,deck,owner,depth=1,max_nodes=1)
                self.assertLessEqual(l2,expected);self.assertGreaterEqual(u2,expected)
                self.assertGreater(c2['cuts'],0)
    def test_hu50_fixed_policy_gain_bound_new_family(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.archived_action_projection import ProjectedPolicy
        _,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([100,100])
        p=ProjectedPolicy(17120101)
        with self.assertRaisesRegex(ValueError,'identity'):
            b.evaluate(native,game,p,expected_digest='not-policy',owner=0,n=2,seed=1,depth=2,max_nodes=1000)
        for owner in (0,1):
            r=b.evaluate(native,game,p,expected_digest=p.policy_digest,owner=owner,n=16,seed=92120261216+owner,depth=2,max_nodes=1000)
            self.assertLessEqual(r['BR_relaxed_upper'],50.);self.assertGreaterEqual(r['gain_upper'],0.)
            self.assertGreater(r['counts']['owner_legal_edges'],0)
            self.assertFalse(r['formal_pass']);self.assertIsNone(r['full_native_BR_upper'])
            print('FROZEN_POLICY_BR_QA',json.dumps({k:v for k,v in r.items() if k!='policy_digest'},sort_keys=True),flush=True)
