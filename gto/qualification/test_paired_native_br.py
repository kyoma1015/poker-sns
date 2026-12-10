"""Independent paired conditional expectation checks; no historical replay."""
import json,os,random,unittest
from fractions import Fraction as F
from unittest.mock import patch
from gto.qualification import paired_native_br as p

class Uniform:
    policy_digest='new-paired-native-uniform-fixture'
    def row(self,o,average=False):return [1/len(o.actions)]*len(o.actions)

class FoldPressure:
    policy_digest='new-paired-native-fold-pressure-fixture'
    def row(self,o,average=False):
        if 0 in o.actions:return [63/64 if x==0 else 1/64 if x==1 else 0 for x in o.actions]
        return [float(x==1) for x in o.actions]

def profile_oracle(q,owner):
    bb=q.identity['config']['rules']['bb'];v=[None]*len(q.nodes)
    for k in range(len(v)-1,-1,-1):
        a=q.nodes[k]
        if a['actor']<0:v[k]=F(int(a['utility_chips'][0,owner]),bb)
        else:v[k]=sum(v[j] for j in a['children'])/len(a['children'])
    return v[0]

class PairedNative(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gto.qualification.build import load
        _,cls.native=load(os.environ['QUALIFICATION_BUILD'])
    def test_exact_oracle_and_conservative_frontier(self):
        from gto.native.training import NativeGame
        from gto.qualification.multiplayer_joint import Joint
        from gto.qualification.clairvoyant_deal_dp import deal_upper
        g=NativeGame([4,4]);policy=Uniform();rng=random.Random(9212026121107)
        for _ in range(3):
            deck=rng.sample(range(52),52)
            q=Joint(self.native,g,[deck],[1.],max_nodes=5000,max_seconds=10,action_scope='native')
            for owner in (0,1):
                br=deal_upper(q,owner,{});base=profile_oracle(q,owner)
                r=p.envelope(self.native,g,policy,deck,owner,max_expansions=5000,max_edges=10000)
                self.assertEqual(r['br'],(br,br));self.assertEqual(r['profile'],(base,base))
                self.assertEqual(r['gain_upper'],br-base)
                r=p.envelope(self.native,g,policy,deck,owner,max_expansions=1,max_edges=1)
                self.assertLessEqual(r['br'][0],br);self.assertGreaterEqual(r['br'][1],br)
                self.assertLessEqual(r['profile'][0],base);self.assertGreaterEqual(r['profile'][1],base)
                self.assertGreaterEqual(r['gain_upper'],br-base)
    def test_fresh_hu50_fixture_conditional_bound(self):
        from gto.native.training import NativeGame
        g=NativeGame([100,100]);policy=FoldPressure()
        deck=random.Random(9212026121108).sample(range(52),52)
        r=p.envelope(self.native,g,policy,deck,0,max_expansions=1200,max_edges=30000)
        self.assertLess(r['gain_upper'],100);self.assertLessEqual(r['counts']['edges'],30000)
        self.assertGreaterEqual(r['counts']['owner_legal_edges'],99)
        print('PAIRED_NATIVE_QA='+json.dumps(dict(gain=float(r['gain_upper']),br=list(map(float,r['br'])),
          profile=list(map(float,r['profile'])),**r['counts'],scope='fresh single-deal fixture, not original-policy certificate'),sort_keys=True),flush=True)
    def test_direct_paired_confidence_avoids_marginal_variance(self):
        from types import SimpleNamespace
        policy=SimpleNamespace(policy_digest='new-perfect-correlation-fixture')
        from unittest.mock import Mock
        values=[F(-40),F(40)]*256
        with patch.object(p.b,'support',return_value=(F(-50),F(50),2)),patch.object(p,'envelope',side_effect=[
          dict(br=(v+F(1),v+F(1)),profile=(v,v),gain_upper=F(1),counts={}) for v in values]):
            r=p.evaluate(None,None,policy,expected_digest=policy.policy_digest,owner=0,n=512,seed=9212026121109,max_expansions=1,max_edges=1)
        self.assertEqual(r['paired_sample_variance'],0.)
        self.assertLess(r['paired_gain_upper'],r['marginal_gain_upper'])
        self.assertFalse(r['formal_pass']);self.assertIsNone(r['full_native_BR_upper'])
        print('PAIRED_STAT_QA='+json.dumps({k:r[k] for k in ('paired_gain_upper','marginal_gain_upper','paired_sample_variance')},sort_keys=True),flush=True)
