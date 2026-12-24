"""Real restore control flow with synthetic local IO seams; no original assets."""
import contextlib,io,json,os,random,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from gto.qualification.build import load
from gto.qualification import frozen_original_eval as original, frozen_snapshot as bundle,stream_numeric,cf_refine as cf,aligned_policy,nut_completion,snapshot_learning
from gto.qualification.residual_eval import posterior_math, posterior_process
from gto.qualification.residual_eval.test_posterior_math import Selective,plan

class RestoredRoute(unittest.TestCase):
    @classmethod
    def setUpClass(cls):_,cls.native=load(os.environ['QUALIFICATION_BUILD'])
    def fixture(self,mutation=None):
        q=SimpleNamespace(R=np.array([1.,2.]),A=np.array([3.,4.]),prior=np.array([.5,.5]),visits=np.array([2,3],dtype=np.uint64))
        rng=random.Random(7);p=Selective();chain=[dict(id=1,digest='sha256:'+'b'*64)]
        previous=dict(mode='historical',source_sha='c'*64,selected_array_SHA={f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS},selected_rng=json.loads(json.dumps(rng.getstate())))
        selected=dict(numeric_restore_order=chain,policy_digest=p.policy_digest);seen=[]
        def execute(native,game,policy,request,*,expected_digest,verify_unchanged):
            self.assertIs(native,self.native);self.assertIs(policy,p);self.assertEqual(expected_digest,p.policy_digest)
            self.assertEqual(request['schema'],'posterior-math-v1');self.assertTrue(verify_unchanged());seen.append('called')
            if mutation=='array':q.R[0]+=1
            if mutation=='rng':rng.random()
            self.assertTrue(verify_unchanged());return dict(marker='synthetic IO seam only',formal_pass=False)
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/'placeholder-not-snapshot';file.write_bytes(b'fixture')
            def extract(stream,root,sha):root.mkdir(parents=True);return {}
            loader=SimpleNamespace(module=lambda name:None,restore=lambda:(q,dict(parent=object(),policy=SimpleNamespace(native=self.native)),rng))
            with contextlib.ExitStack() as stack:
                stack.enter_context(patch.dict(os.environ,{'PATH':os.environ['PATH']},clear=True))
                stack.enter_context(patch.object(original,'select_inputs',return_value=(selected,[file],previous)))
                stack.enter_context(patch.object(original.shutil,'disk_usage',return_value=SimpleNamespace(free=4*1024**3)))
                stack.enter_context(patch.object(bundle,'extract',side_effect=extract));stack.enter_context(patch.object(bundle,'Loader',return_value=loader))
                stack.enter_context(patch.object(snapshot_learning,'restore_parents',return_value=(q,rng)))
                stack.enter_context(patch.object(cf,'Policy',return_value=p));stack.enter_context(patch.object(aligned_policy,'Policy',return_value=p));stack.enter_context(patch.object(nut_completion,'Policy',return_value=p))
                stack.enter_context(patch.object(posterior_process,'hard_evaluate',side_effect=execute))
                stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                result=original.restore_and_evaluate(folder,17120101,context='all',labels=(),n=0,max_paths=0,posterior_math_request=plan(labels=('AA',)))
        self.assertEqual(seen,['called']);return result
    def test_actual_restore_branch_passes_verified_policy_and_returns_without_legacy_eval(self):
        r=self.fixture();self.assertTrue(r['optimizer_unchanged']);self.assertEqual(r['learning_updates'],0)
        self.assertEqual(r['posterior_math']['marker'],'synthetic IO seam only')
    def test_array_or_rng_mutation_prevents_any_returned_result(self):
        for kind in ('array','rng'):
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,'arrays/RNG/digest'):self.fixture(kind)
    def test_mixing_with_old_tasks_refused_before_input_read(self):
        for change in ({'residual_only':True},{'nonterminal_only':True},{'jam_n':1},{'n':1},{'labels':('AA',)},{'residual_estimator':'fold-rb-v1'}):
            opts=dict(context='all',labels=(),n=0,max_paths=0,posterior_math_request=plan());opts.update(change)
            with patch.object(original,'select_inputs',side_effect=AssertionError('must not read')),self.assertRaises(ValueError):
                original.restore_and_evaluate('/no-assets',17120101,**opts)
