import os,unittest
from gto.qualification.native_exact_witness import generate

class Witness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gto.qualification.build import load
        _,cls.native=load(os.environ['QUALIFICATION_BUILD'])
    def test_native_full_leaf_witness_matches_independent_oracle(self):
        from gto.native.training import NativeGame
        from gto.qualification.multiplayer_joint import Joint,path_br
        d=list(range(52));other=d[:2]+d[4:6]+d[2:4]+d[6:]
        game=NativeGame([5,4]);q=Joint(self.native,game,[d,other],[.25,.75],action_scope='native')
        r=generate(self.native,game,[d,other],[.25,.75])
        for owner,row in enumerate(r['results']):
            exact=path_br(q,q.policy(),owner)
            self.assertLessEqual(row['BR_interval'][0],exact)
            self.assertGreaterEqual(row['BR_interval'][1],exact)
            self.assertLess(row['BR_interval'][1]-row['BR_interval'][0],1e-12)
        self.assertEqual(q.t,0);self.assertFalse(r['formal_pass']);self.assertIsNone(r['all_chance_error_upper'])
        self.assertEqual(r['witness_SHA256'],generate(self.native,game,[d,other],[.25,.75])['witness_SHA256'])
    def test_native_root_cuts_enclose_full_game_and_not_physical_cap(self):
        from gto.native.training import NativeGame
        d=list(range(52));game=NativeGame([4,4])
        full=generate(self.native,game,[d],[1.])
        cut=generate(self.native,game,[d],[1.],cut_depth=1,quantify_uncertainty=True)
        for x,y in zip(full['results'],cut['results']):
            self.assertLessEqual(y['BR_interval'][0],x['BR_interval'][0])
            self.assertGreaterEqual(y['BR_interval'][1],x['BR_interval'][1])
        self.assertIn('uniform_frontier_uncertainty',cut['results'][0])
        self.assertIn('interval_export_width_excess_upper',cut['results'][0]['uniform_frontier_uncertainty'])
        self.assertIn('caller process hard deadline',cut['resource_scope'])
        self.assertTrue(cut['integer_native_settlement']);self.assertIsNone(cut['full_native_BR_upper'])
    def test_resource_exhaustion_does_not_issue_partial_witness(self):
        from gto.native.training import NativeGame
        with self.assertRaisesRegex(ValueError,'finite tree/time cap; nodes=1'):generate(self.native,NativeGame([100,100]),[list(range(52))],[1.],max_nodes=1)

    def test_world_caps_reject_before_native_construction(self):
        from unittest.mock import patch
        from gto.native.training import NativeGame
        from gto.qualification import native_exact_witness as w
        with patch.object(w,'Joint') as build:
            for decks,weights,nodes in [([list(range(52))]*33,[1/33]*33,100),([list(range(52))]*3,[1/3]*3,100000),([list(range(52))],[1.]*1000,100)]:
                with self.assertRaisesRegex(ValueError,'bounded finite worlds'):generate(self.native,NativeGame([4,4]),decks,weights,max_nodes=nodes)
            build.assert_not_called()
