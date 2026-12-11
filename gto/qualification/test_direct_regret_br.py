"""Independent direct-regret bound tests on new synthetic and native deals."""
import json,os,random,unittest
from fractions import Fraction as F
from gto.qualification import direct_regret_br as d

class Uniform:
    policy_digest='new-direct-regret-uniform-fixture'
    def row(self,o,average=False):return [F(1,len(o.actions))]*len(o.actions)

def profile_oracle(q,owner):
    bb=q.identity['config']['rules']['bb'];v=[None]*len(q.nodes)
    for k in range(len(v)-1,-1,-1):
        a=q.nodes[k]
        if a['actor']<0:v[k]=F(int(a['utility_chips'][0,owner]),bb)
        else:v[k]=sum(v[j] for j in a['children'])/len(a['children'])
    return v[0]

class DirectRegret(unittest.TestCase):
    def test_shared_uncertainty_cancellation(self):
        n=d.Node(None,None,F(-50),F(50))
        a=d.Node(None,n,F(-50),F(50));a.gain=F(0);a.target=None
        b=d.Node(None,n,F(-50),F(50));b.gain=F(2)
        n.children=[(F(3,4),a),(F(1,4),b)];n.refresh()
        self.assertEqual(n.bu-n.pl,100);self.assertEqual(n.gain,F(1,2))
        n=d.Node(None,None,F(-50),F(50));a=d.Node(None,n,F(-50),F(50));a.gain=F(2)
        n.owner=True;n.children=[(F(1),a)];n.refresh()
        self.assertEqual(n.gain,2);self.assertEqual(n.bu-n.pl,100)
    def test_owner_zero_weight_alternative_not_dropped(self):
        n=d.Node(None,None,F(-50),F(50));n.owner=True
        a=d.Node(None,n,F(-2),F(-2));b=d.Node(None,n,F(4),F(4))
        n.children=[(F(1),a),(F(0),b)];n.refresh()
        self.assertEqual(n.gain,6)
    def test_exact_native_oracle_and_caps(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.multiplayer_joint import Joint
        from gto.qualification.clairvoyant_deal_dp import deal_upper
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        g=NativeGame([4,4]);p=Uniform();rng=random.Random(92120261211191)
        for _ in range(3):
            deck=rng.sample(range(52),52)
            q=Joint(native,g,[deck],[1.],max_nodes=5000,max_seconds=10,action_scope='native')
            for owner in (0,1):
                exact=deal_upper(q,owner,{})-profile_oracle(q,owner)
                r=d.envelope(native,g,p,deck,owner,max_expansions=5000,max_edges=10000)
                self.assertEqual(r['gain_upper'],exact)
                r=d.envelope(native,g,p,deck,owner,max_expansions=3,max_edges=30)
                self.assertLessEqual(exact,r['gain_upper'])
                self.assertLessEqual(r['gain_upper'],r['marginal_gap'])
                self.assertLessEqual(r['counts']['edges'],30)
    def test_new_hu50_fixture_bound(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        class FoldPressure:
            def row(self,o,average=False):
                if 0 in o.actions:return [F(63,64) if k==0 else F(1,64) if k==1 else F(0) for k in o.actions]
                return [F(int(k==1)) for k in o.actions]
        g=NativeGame([100,100]);deck=random.Random(92120261211192).sample(range(52),52)
        r=d.envelope(native,g,FoldPressure(),deck,0,max_expansions=400,max_edges=10000)
        self.assertLessEqual(r['gain_upper'],r['marginal_gap'])
        self.assertLessEqual(r['counts']['edges'],10000)
        print('DIRECT_REGRET_QA='+json.dumps(dict(gain=float(r['gain_upper']),marginal=float(r['marginal_gap']),**r['counts'],scope='new HU50 fixture, not actual frozen policy'),sort_keys=True),flush=True)
