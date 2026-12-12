"""Independent fixed-plan dispatch and non-overlap regressions."""
import ast,inspect,json,os,re,unittest
from pathlib import Path
from unittest.mock import patch,Mock
from types import SimpleNamespace
from gto.qualification import fixed_eval_plan as p,fixed_eval_dispatch as d,fixed_action_ev as a

class FixedPlan(unittest.TestCase):
    def test_exact_coverage_budget_and_matrix(self):
        r=p.validate_coverage()
        self.assertEqual(r['units'],52);self.assertEqual(r['new_jam_cells'],996)
        self.assertEqual(r['new_fold_cells'],996)
        self.assertEqual(r['fresh_nonfold_nonjam_cells'],84838)
        self.assertEqual(r['br_decks'],512)
        self.assertEqual(r['max_jam_samples'],996*2**25)
        self.assertEqual(r['max_action_paths'],24*32768)
        self.assertEqual(r['max_response_rows'],2*1326*251)
        root=Path(__file__).resolve().parents[2]
        w=(root/'.github/workflows/gto-pr120-approved-readonly.yml').read_text()
        pairs=[dict(seed=int(s),task=t) for s,t in re.findall(r'^          - seed: (\d+)\n            task: ([\w-]+)$',w,re.M)]
        self.assertEqual(pairs,p.matrix());self.assertEqual(len(set((x['seed'],x['task']) for x in pairs)),52)
        self.assertEqual(w.count('contents: write'),1);self.assertEqual(w.count('GH_TOKEN:'),1)
        self.assertEqual(w.count('vars.GTO_PR120_APPROVED_READ_SHA == github.sha'),14)
        self.assertEqual(w.count('vars.GTO_PR120_APPROVED_LEARNING_SHA != github.sha'),14)
        self.assertIn('needs: [collect]',w);self.assertIn('max-parallel: 2',w)
        self.assertIn('approved_readonly_eval '+chr(36)+'{{ matrix.seed }} '+chr(36)+'{{ matrix.task }}',w)
        print('FIXED_PLAN='+json.dumps(r,sort_keys=True),flush=True)
    def test_no_old_tasks_or_arbitrary_budgets(self):
        for seed,task in [(17120101,'all'),(17120102,'rfi'),(0,'br-0'),(17120101,'jam-rfi-4'),(17120102,'br-2')]:
            with self.assertRaises(ValueError):p.unit(seed,task)
        from gto.qualification import frozen_original_eval as f
        with self.assertRaisesRegex(ValueError,'cannot override'):
            f.restore_and_evaluate('/no-data',17120101,context='all',labels=('AA',),n=0,max_paths=0,fixed_task='br-0')
    def test_jam_dispatch_excludes_prior_success(self):
        seed=17120101;task='jam-rfi-0';u=p.unit(seed,task);policy=SimpleNamespace(policy_digest=u['policy_digest'])
        rows={k:dict(EV=0.,halfwidth=.04,n=2,proposal_precision_pass=True) for k in u['jam_labels']}
        payload=dict(rows=rows,samples=2*len(rows),planned_samples=2*len(rows),precision_cells=len(rows))
        check=Mock()
        from gto.qualification import planned_jam_ev
        with patch.object(planned_jam_ev,'evaluate',return_value=payload) as fn:
            r=d.run(None,None,policy,seed,task,check)
        self.assertEqual(fn.call_args.kwargs['completed'],p.DONE)
        self.assertFalse(set(fn.call_args.args[4])&set(p.DONE))
        self.assertEqual(r['precision_cells'],len(rows));self.assertFalse(r['formal_pass'])
        self.assertNotIn('rows',r);check.assert_called_once()
    def test_action_dispatch_rejects_repeated_jam(self):
        seed=17120102;task='action-rfi-0';u=p.unit(seed,task);policy=SimpleNamespace(policy_digest=u['policy_digest'])
        rows={k:dict(EVs={'102':{'proposal_precision_pass':True}}) for k in u['labels']}
        with patch.object(a,'evaluate',return_value=dict(contexts={'rfi':{'rows':rows,'legal_actions':list(range(98))+[102]}},paths=0,response_rows=0)):
            with self.assertRaisesRegex(ValueError,'missing or repeated native action cell'):d.run(None,None,policy,seed,task,Mock())
    def test_br_dispatch_uses_new_method_only(self):
        seed=17120102;task='br-1';u=p.unit(seed,task);policy=SimpleNamespace(policy_digest=u['policy_digest'])
        from gto.qualification import paired_native_br
        r=dict(owner=1,n=128,gain_upper=80.,paired_gain_upper=80.,marginal_gain_upper=100.,
            mean_paired_gain_upper=60.,BR_relaxed_upper=40.,baseline_EV_lower=-50.,confidence=.999)
        with patch.object(paired_native_br,'evaluate',return_value=r) as fn:
            result=d.run(None,None,policy,seed,task,Mock())
        self.assertEqual(fn.call_args.kwargs['owner'],1);self.assertEqual(fn.call_args.kwargs['n'],128)
        self.assertEqual(result['gain_upper'],80.);self.assertFalse(result['formal_pass'])
    def test_fresh_action_excludes_fold_and_jam_rollouts(self):
        seed=17120101;task='action-rfi-0';u=p.unit(seed,task)
        policy=SimpleNamespace(policy_digest=u['policy_digest'])
        acts=list(range(98))+[102]
        pairs=[(0,1),(2,3)];weights=[3,5]
        from fractions import Fraction as F
        from gto.abstract.model import CLASSES,classes
        groups=dict(zip(CLASSES,classes()))
        expected=a.compatible(groups,pairs,weights)
        with patch.object(a.base,'posterior',return_value=(0,acts,pairs,weights)), \
             patch.object(a,'exact_fold',return_value=dict(proposal_precision_pass=True)), \
             patch.object(a,'response_table',return_value=(F(1),[F(1),F(1)],2)) as table, \
             patch.object(a,'residual_value') as rollout:
            r=a.evaluate(None,None,policy,u)
        self.assertEqual(r['paths'],0);rollout.assert_not_called()
        self.assertEqual(table.call_count,len(u['action_indices']))
        selected={str(tuple(x for x in acts if x not in (0,102))[i]) for i in u['action_indices']}
        self.assertTrue(all(c.args[4] not in (0,102) for c in table.call_args_list))
        for label,row in r['contexts']['rfi']['rows'].items():
            values=row['EVs']
            if not expected[label]:self.assertIsNone(values);continue
            self.assertEqual(set(values),selected|({'0'} if label in u['fold_labels'] else set()))
            self.assertTrue(all(x['proposal_precision_pass'] for x in values.values()))
    def test_modified_entrypoints_compile(self):
        root=Path(__file__).resolve().parent
        for f in ('approved_readonly_eval.py','frozen_original_eval.py','fixed_eval_plan.py','fixed_eval_dispatch.py','fixed_action_ev.py'):
            ast.parse((root/f).read_text())
        from gto.qualification import approved_readonly_eval as r
        code=inspect.getsource(r.run)
        self.assertLess(code.index('unit(seed,context)'),code.index('client=ReadOnlyTransport()'))
        code=inspect.getsource(r.offline)
        self.assertIn('fixed_task=context',code);self.assertNotIn('jam_n=2**25',code)
