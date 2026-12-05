import json,random,tempfile,unittest
from pathlib import Path
import numpy as np
from gto.qualification import standalone_numeric as s,stream_numeric as stream,active_chance as ac,public_chance_solver as pcs,stream_sampling as ss
from gto.qualification.policy import sha

class StandaloneNumeric(unittest.TestCase):
    def test_parent_free_real_game_arrays_rng_nextstep_and_partial_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib=ac.build(Path(tmp)/'build')
            nodes=[dict(actor=0,children=[1,2],round=0),dict(actor=-1,children=[],round=0,c0=-.5),dict(actor=-1,children=[],round=3,c0=-3,c1=6)]
            blocks=[dict(pcs.block(lib,[0,5,10,15,20],1.),stratum=(0,0,0))]
            for seed in (17120101,17120102):
                q=ss.Game(lib,nodes,blocks);q.step();rng=random.Random(seed);rng.random()
                folder=Path(tmp)/str(seed);identity=dict(sources={str(Path(s.__file__)):sha(Path(s.__file__))},binary_sha256=sha(Path(lib._name)))
                s.save(q,folder,identity,rng,reserve=0,shard_bytes=128)
                meta=s.metadata(folder,lib)
                self.assertFalse(meta['parent_required']);np.testing.assert_array_equal(q.A,s.read_array(folder,meta,'A'))
                r,_,rr=s.restore(folder,lib)
                for field in stream.FIELDS:np.testing.assert_array_equal(getattr(q,field),getattr(r,field))
                self.assertEqual(rng.getstate(),rr.getstate());self.assertEqual(rng.getrandbits(128),rr.getrandbits(128))
                q.step()
                from gto.qualification.compact_memory import trim
                trim();r.step()
                for field in stream.FIELDS:np.testing.assert_array_equal(getattr(q,field),getattr(r,field))
                import io,tarfile,hashlib
                buf=io.BytesIO();receipt=s.archive(q,buf,identity,rng)
                self.assertEqual(receipt['sha256'],hashlib.sha256(buf.getvalue()).hexdigest())
                target=Path(tmp)/f'archive-{seed}';target.mkdir()
                with tarfile.open(fileobj=io.BytesIO(buf.getvalue()),mode='r:') as tar:
                    for member in tar:
                        self.assertEqual(Path(member.name).name,member.name)
                        (target/member.name).write_bytes(tar.extractfile(member).read())
                restored,_,arng=s.restore(target,lib)
                for field in stream.FIELDS:np.testing.assert_array_equal(getattr(q,field),getattr(restored,field))
                self.assertEqual(rng.getstate(),arng.getstate())
                with self.assertRaises(OSError):s.archive(q,io.BytesIO(),identity,rng,max_bytes=1)
                with self.assertRaises(FileExistsError):s.save(q,folder,identity,rng,reserve=0)
                part=next(folder.glob('R-*.zst'));part.write_bytes(part.read_bytes()+b'bad')
                with self.assertRaises(ValueError):s.read_array(folder,meta,'R')

    def test_count_no_output_and_fail_before_writing(self):
        import subprocess
        raw=b'abc'*100000
        self.assertEqual(s.compressed_size(iter([raw])),len(subprocess.check_output(['zstd','-q','-1','-c'],input=raw)))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(OSError):s.save(None,Path(tmp)/'cp',{},None,reserve=10**30)
            self.assertEqual(list(Path(tmp).iterdir()),[])
