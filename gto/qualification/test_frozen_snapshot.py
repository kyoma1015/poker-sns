import io,json,os,random,tempfile,unittest,pickle,subprocess
from pathlib import Path
import numpy as np
from gto.qualification import frozen_snapshot as bundle,active_chance as ac,stream_sampling as ss,public_chance_solver as pcs,sparse_solver as sparse
from gto.qualification.build import load
from gto.qualification.policy import sha

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'actual native build required')
class FrozenSnapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build=tempfile.TemporaryDirectory(prefix='frozen-snapshot-fixture-')
        cls.lib=ac.build(Path(cls.build.name)/'active')
        cls.module=sparse.build(Path(cls.build.name)/'sparse',os.environ['QUALIFICATION_BUILD'])
    @classmethod
    def tearDownClass(cls):cls.build.cleanup()
    def test_complete_frozen_sparse_numeric_rng_and_nextstep(self):
        from gto.abstract import model
        from gto.qualification.native_mccfr import betting
        from gto.qualification.public_response import observe
        rules,native=load(os.environ['QUALIFICATION_BUILD'])
        from gto.qualification import stream_features
        lib=self.lib;module=self.module
        pins={'binaries':{'active':sha(Path(lib._name)),'features':sha(Path(stream_features.build()._name)),
                         'native':sha(Path(native.__file__)),'sparse':sha(Path(module.__file__))}}
        classes=[-1]*2704
        for c,group in enumerate(model.classes()):
            for a,b in group:classes[a*52+b]=classes[b*52+a]=c
        warm=dict(pi=np.empty(0),support=np.zeros(0,dtype=np.uint8),classes=classes,equity=[.5]*169,nodes=[])
        with bundle.capture_sparse_constructors() as captured:
            frozen=sparse.Solver(module,warm,{'fixture':True},123,rows=1000,node_cap=100)
        frozen.native=native;frozen.rules=None
        from gto.qualification.native_mccfr import digest
        freeze=os.memfd_create('fixture-freeze',os.MFD_CLOEXEC)
        try:frozen.core.save('/proc/self/fd/'+str(freeze),digest(frozen.identity));frozen.checkpoint_hash=bundle.fd_sha(freeze)
        finally:os.close(freeze)
        nodes=[dict(actor=0,children=[1,2],round=0,native_prefix=[],native_actions=[0,1]),dict(actor=-1,children=[],round=0,c0=-.5),dict(actor=-1,children=[],round=3,c0=-3,c1=6)]
        q=ss.Game(lib,nodes,[dict(pcs.block(lib,[0,5,10,15,20],1.),stratum=(0,0,0))]);q.step()
        from gto.qualification import cf_refine as cf,sampling_policy,public_stream_batch as chance
        parent=cf.Parent(sampling_policy.Policy(q,frozen,{'fixture':True}));parent.slim();policy=cf.Policy(q,parent,{'fixture':True})
        rng=random.Random(17120101);observation=observe(betting(rules),(48,49),[]);before=policy.row(observation,True)
        clone=random.Random();clone.setstate(rng.getstate());draw=clone.getrandbits(64)
        other=cf.next_bank(q,chance.catalog(lib,draw),parent);other.step()
        # The new wrapper uses the existing streamed XOR reader unchanged.
        from gto.qualification.snapshot_learning import delta_archive
        from gto.qualification import stream_numeric
        import tarfile,shutil
        identity=dict(sources={'gto/qualification/snapshot_learning.py':sha(Path('gto/qualification/snapshot_learning.py'))},binary_sha256=sha(Path(lib._name)),frozen_fallback_asset=123)
        unchanged={f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS}
        with self.assertRaises(OSError):delta_archive(other,q,io.BytesIO(),identity,rng,256)
        self.assertEqual(unchanged,{f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS})
        with tempfile.TemporaryDirectory() as checkpoint:
            data=io.BytesIO();delta_archive(other,q,data,identity,rng,16*1048576);data.seek(0)
            with tarfile.open(fileobj=data,mode='r|') as archive:
                for item in archive:
                    with (Path(checkpoint)/item.name).open('xb') as out:shutil.copyfileobj(archive.extractfile(item),out)
            decoded,meta,rr=stream_numeric.restore(checkpoint,q)
            self.assertEqual({f:stream_numeric.array_sha(getattr(decoded,f)) for f in bundle.FIELDS},{f:stream_numeric.array_sha(getattr(other,f)) for f in bundle.FIELDS})
            self.assertEqual(rr.getstate(),rng.getstate())
            nextdraw=rr.getrandbits(64);blocks=chance.catalog(lib,nextdraw)
            expected=cf.next_bank(other,blocks,parent);expected.step()
            replayed=cf.next_bank(decoded,blocks,parent);replayed.step()
            self.assertEqual({f:stream_numeric.array_sha(getattr(expected,f)) for f in bundle.FIELDS},{f:stream_numeric.array_sha(getattr(replayed,f)) for f in bundle.FIELDS})
        graph=dict(policy=policy,parent=parent,selected_aux={'initial_average':np.zeros(q.S),'initial_regret':np.zeros(q.S)},
            expected_rows=[(tuple(vars(observation).values()),before)],expected_policy=policy.policy_digest,
            next_draw=str(draw),next_SHA={f:bundle.streamed.array_sha(getattr(other,f)) for f in bundle.FIELDS},
            original_array_SHA={f:bundle.streamed.array_sha(getattr(q,f)) for f in bundle.FIELDS},seed=17120101,selection_mode='historical',fixture_blob=random.Random(7).randbytes(2*1048576+17))
        with tempfile.TemporaryDirectory() as tmp:
            fd=os.memfd_create('test-frozen-bundle',os.MFD_CLOEXEC)
            try:
                with os.fdopen(os.dup(fd),'wb') as out:receipt=bundle.export(q,graph,rng,captured,out,root=Path.cwd(),pins=pins)
                target=Path(tmp)/'restored'
                with os.fdopen(os.dup(fd),'rb') as arc:manifest=bundle.extract(arc,target,receipt['sha256'])
                report=target/'result.json';script=target/'sources/gto/qualification/snapshot_worker.py'
                result=subprocess.check_output([__import__('sys').executable,'-I',str(script),'--verify',str(target),str(report),str(Path.cwd())],env={'PATH':os.environ['PATH'],'OPENBLAS_NUM_THREADS':'1'},text=True)
                self.assertIn('independent_restore_PASS',result)
                record=json.loads(report.read_text());self.assertTrue(record['parent_recompute_not_used']);self.assertEqual(record['denied_original_or_network_attempts'],[])
                self.assertTrue(manifest['includes_frozen_graph']);self.assertFalse(manifest['independent_restore_verified'])
                self.assertGreater(len(manifest['graph_parts']),1)
                self.assertTrue(all(manifest['files'][p]['bytes']<=1048576 for p in manifest['graph_parts']))
                config=target/'learning-config.json';config.write_text(json.dumps(dict(seed=17120101,remaining_bytes=0)))
                learner=target/'sources/gto/qualification/snapshot_learning.py'
                stopped=subprocess.check_output([__import__('sys').executable,'-I',str(learner),str(target),str(config)],env={'PATH':os.environ['PATH'],'OPENBLAS_NUM_THREADS':'1'},text=True)
                self.assertIn('STOP_BEFORE_LEARNING_STORAGE_RESERVE',stopped)
                self.assertEqual(json.loads((target/'learning-report.json').read_text())['learning_updates'],0)
            finally:os.close(fd)

    def test_restricted_reader_rejects_non_model_globals(self):
        with self.assertRaises(ValueError):bundle.RestrictedReader(io.BytesIO(pickle.dumps(os.system)),None).load()
