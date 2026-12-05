import json,random,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from gto.qualification import stream_numeric as s,active_chance as ac,public_chance_solver as pcs,stream_sampling as ss
from gto.qualification.policy import sha


class StreamNumeric(unittest.TestCase):
    def test_real_arrays_rng_nextstep_and_legacy_decoder(self):
        from gto.qualification import refine_checkpoint as legacy
        with tempfile.TemporaryDirectory() as tmp:
            lib=ac.build(str(Path(tmp)/'build'))
            nodes=[dict(actor=0,children=[1,2],round=0),dict(actor=-1,children=[],round=0,c0=-.5),dict(actor=-1,children=[],round=3,c0=-3,c1=6)]
            blocks=[dict(pcs.block(lib,[0,5,10,15,20],1.),stratum=(0,0,0))]
            parent=ss.Game(lib,nodes,blocks);q=ss.Game(lib,nodes,blocks);q.step()
            for seed in (17120101,17120102):
                rng=random.Random(seed);rng.random();folder=Path(tmp)/str(seed)
                identity=dict(nodes=nodes,splits=[],sources={str(Path(s.__file__)):sha(Path(s.__file__))},binary_sha256=sha(Path(lib._name)))
                s.save(q,parent,folder,identity,rng,shard_bytes=128,reserve=0)
                r,_,rr=s.restore(folder,parent);old,_,_=legacy.restore(folder,parent)
                for field in s.FIELDS:
                    np.testing.assert_array_equal(getattr(q,field),getattr(r,field));np.testing.assert_array_equal(getattr(q,field),getattr(old,field))
                self.assertEqual(rng.getstate(),rr.getstate())
                self.assertEqual(rng.getrandbits(64),rr.getrandbits(64))
                q.step();r.step()
                for field in s.FIELDS:np.testing.assert_array_equal(getattr(q,field),getattr(r,field))
                with self.assertRaises(FileExistsError):s.save(q,parent,folder,identity,rng,reserve=0)
                part=next(folder.glob('R-*.zst'));part.write_bytes(part.read_bytes()+b'broken')
                with self.assertRaisesRegex(ValueError,'shard path/SHA'):s.restore(folder,parent)

    def test_capacity_failure_and_atomic_no_replace(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);old=root/'published';old.mkdir();(old/'proof').write_bytes(b'old')
            stage=root/'stage';stage.mkdir();(stage/'proof').write_bytes(b'new')
            with self.assertRaises(OSError):s.publish(stage,old)
            self.assertEqual((old/'proof').read_bytes(),b'old');self.assertTrue(stage.exists())
            with self.assertRaises(OSError):s.capacity(root,1,10**30)
            with patch.object(s,'capacity',side_effect=OSError(28,'injected ENOSPC')):
                with self.assertRaises(OSError):s.compressed(root/'partial',iter([b'x'*10000]),0)
            self.assertEqual((old/'proof').read_bytes(),b'old')
