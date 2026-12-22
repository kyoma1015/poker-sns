import json,os,random,unittest
from fractions import Fraction as F
from gto.qualification import approved_readonly_eval as a,best_first_native_br as b
from gto.qualification.draft_storage_gate import Blocked

class ReadGate(unittest.TestCase):
    def env(self):
        return dict(GITHUB_REPOSITORY='kyoma1015/poker-sns',GITHUB_EVENT_NAME='push',
            GITHUB_REF='refs/heads/codex/c-native-hand169-bridge-20261023',
            GITHUB_SHA='a'*40,GTO_PR120_APPROVED_READ_SHA='a'*40,GH_TOKEN='test-only')
    def test_exact_dedicated_sha_and_no_mutation(self):
        e=self.env();a.authorize(e)
        for k,v in (('GITHUB_SHA','b'*40),('GITHUB_REF','refs/heads/fix/gto-pr120-privacy-isolated-20261211'),
                    ('GTO_PR120_APPROVED_READ_SHA',''),('GITHUB_EVENT_NAME','pull_request'),('GH_TOKEN','')):
            with self.subTest(field=k),self.assertRaises(Blocked):a.authorize(dict(e,**{k:v}))
        # Do not initialize a real transport or invoke network.
        t=object.__new__(a.ReadOnlyTransport)
        with self.assertRaises(Blocked):t.request('https://api.github.com/repos/kyoma1015/poker-sns/releases/470806129',method='POST')
        with self.assertRaises(Blocked):t.upload(None,None,None,None)
    def test_exact_bounded_input_plan(self):
        for seed in a.gate.SEEDS:
            rows=a.inputs(seed)
            self.assertEqual(len(rows),9 if seed==17120101 else 8)
            self.assertEqual(len({r['id'] for r in rows}),len(rows))
            self.assertLess(sum(r['size'] for r in rows),a.gate.PER_SEED)
        with self.assertRaises(Blocked):a.inputs(1)

class Uniform:
    policy_digest='fresh-best-first-uniform-fixture'
    def row(self,o,average=False):return [1/len(o.actions)]*len(o.actions)

class FoldPressure:
    policy_digest='fresh-best-first-causal-fold-pressure-fixture'
    def row(self,o,average=False):
        if 0 in o.actions:return [63/64 if x==0 else 1/64 if x==1 else 0 for x in o.actions]
        return [float(x==1) for x in o.actions]

class BestFirst(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gto.qualification.build import load
        _,cls.native=load(os.environ['QUALIFICATION_BUILD'])
    def test_full_native_tiny_oracle_and_caps(self):
        from gto.native.training import NativeGame
        from gto.qualification.multiplayer_joint import Joint
        from gto.qualification.clairvoyant_deal_dp import deal_upper
        g=NativeGame([4,4]);p=Uniform();rng=random.Random(92120261219)
        for _ in range(3):
            deck=rng.sample(range(52),52)
            q=Joint(self.native,g,[deck],[1.],max_nodes=5000,max_seconds=10,action_scope='native')
            for owner in (0,1):
                expected=deal_upper(q,owner,{})
                l,u,c=b.upper_deal(self.native,g,p,deck,owner,max_expansions=5000,max_edges=10000)
                self.assertEqual((l,u),(expected,expected))
                l,u,c=b.upper_deal(self.native,g,p,deck,owner,max_expansions=1,max_edges=1)
                self.assertLessEqual(l,expected);self.assertGreaterEqual(u,expected)
                self.assertLessEqual(c['edges'],1)
    def test_hu50_prioritized_upper_shrinks(self):
        from gto.native.training import NativeGame
        g=NativeGame([100,100]);p=FoldPressure();deck=random.Random(92120261220).sample(range(52),52)
        lo1,hi1,c1=b.upper_deal(self.native,g,p,deck,0,max_expansions=1,max_edges=5000)
        lo2,hi2,c2=b.upper_deal(self.native,g,p,deck,0,max_expansions=800,max_edges=20000)
        self.assertLess(hi2,hi1);self.assertGreaterEqual(lo2,lo1)
        self.assertLessEqual(c2['edges'],20000);self.assertGreaterEqual(c2['owner_legal_edges'],99)
        print('BEST_FIRST_BR_QA',json.dumps(dict(initial_upper=float(hi1),refined_upper=float(hi2),
             lower=float(lo2),**c2,scope='single physical deal causal fixture, NOT trained-policy BR'),sort_keys=True),flush=True)
