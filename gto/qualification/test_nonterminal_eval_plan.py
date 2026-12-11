import os,unittest
from types import SimpleNamespace
from unittest.mock import patch,Mock
from gto.qualification import nonterminal_eval_plan as p

class Plan(unittest.TestCase):
    def test_fixed_scope_excludes_completed_cells_and_learning(self):
        rows=[r for s in p.DIGESTS for r in p.units(s)]
        self.assertEqual(len(rows),12);self.assertEqual(sum(len(r['labels']) for r in rows),48)
        self.assertTrue(all(r['action'] not in (0,102) and r['target']=='actual' for r in rows))
        self.assertEqual(len(p.identity()),64)
        with self.assertRaises(ValueError):p.units(0)
    def test_restored_caller_must_check_unchanged_and_never_invents_on_timeout(self):
        seed=17120102;policy=SimpleNamespace(policy_digest=p.DIGESTS[seed]);verify=Mock()
        with patch.object(p,'validate'),patch.object(p.e,'decompose',side_effect=TimeoutError):
            r=p.run(None,None,policy,seed,verify)
        self.assertEqual(verify.call_count,7);self.assertEqual(len(r['reports']),6)
        self.assertTrue(all(x['result']['rows'] is None for x in r['reports']));self.assertEqual(r['learning_updates'],0)
    @unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native fixture build required')
    def test_all_pilot_actions_are_native_legal_without_querying_policy(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD']);r=p.validate(native,NativeGame([100,100]))
        self.assertEqual((r['Jam_cells'],r['Fold_cells'],r['board_samples']),(0,0,0))
