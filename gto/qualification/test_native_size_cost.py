import os,unittest
from gto.qualification import native_size_cost as cost

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NativeCosts(unittest.TestCase):
    def test_all99_root_and_every_response_are_native_legal_card_independent(self):
        from gto.qualification.build import load
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        support=[0,1,6,7,8,9,10,11,12,16,18,19,100,101,102]
        a=cost.ledger(native,support);b=cost.ledger(native,support,holes=(48,49,44,45))
        self.assertEqual(a['rows'],b['rows'])
        self.assertEqual(a['legal_root_actions'],99)
        self.assertEqual(a['omitted_root_actions'],84)
        root={r['action']:r for r in a['rows']}
        self.assertEqual(root[0]['first_response_actions'],0)
        self.assertEqual(root[102]['first_response_actions'],2)
        self.assertEqual(root[101]['first_response_actions'],3)
        self.assertEqual(root[101]['third_action_histories'],2)
        self.assertGreater(root[6]['public_prefix_nodes_depth3'],root[101]['public_prefix_nodes_depth3'])
        self.assertTrue(all(r['omitted_size_error_upper'] is None for r in a['rows']))
        self.assertIsNone(a['full_native_BR_upper'])
        self.assertFalse(a['full_tree_cost_known'])
        with self.assertRaisesRegex(ValueError,'native legal'):cost.ledger(native,[2])
