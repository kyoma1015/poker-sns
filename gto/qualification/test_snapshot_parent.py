"""A chained XOR must name and require its actual numeric input, not fallback."""
import io,json,os,random,tarfile,tempfile,unittest
from pathlib import Path
import numpy as np
from gto.qualification import active_chance as ac,stream_chance as sc,stream_sampling as ss,public_chance_solver as pcs,stream_numeric as numeric
from gto.qualification.snapshot_learning import delta_archive
from gto.qualification.policy import sha


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NumericParent(unittest.TestCase):
    def test_actual_chained_parent_restores_all_arrays_wrong_full_parent_fails(self):
        from gto.qualification.build import load
        rules,_=load(os.environ['QUALIFICATION_BUILD'])
        with tempfile.TemporaryDirectory() as tmp:
            lib=ac.build(tmp);nodes=sc.expanded_tree(rules,[0,1,102],(23,))
            blocks=[dict(pcs.block(lib,[0,5,10,15,20],1.),stratum='test')]
            full=ss.Game(lib,nodes,blocks)
            previous=ss.Game(lib,nodes,blocks,previous=full);previous.step()
            selected=ss.Game(lib,nodes,blocks,previous=previous);selected.step()
            rng=random.Random(7);out=io.BytesIO()
            identity=dict(frozen_fallback_asset=1,numeric_parent_asset=2,numeric_parent_SHA='sha256:'+'a'*64,sources={},binary_sha256=sha(Path(lib._name)))
            receipt=delta_archive(selected,previous,out,identity,rng,8*1024**2)
            self.assertEqual(receipt['parent_actual_asset'],2)
            folder=Path(tmp)/'delta';folder.mkdir();out.seek(0)
            with tarfile.open(fileobj=out,mode='r|') as tar:
                for member in tar:
                    self.assertTrue(member.isfile());self.assertEqual(Path(member.name).name,member.name)
                    with (folder/member.name).open('xb') as target:target.write(tar.extractfile(member).read())
            restored,meta,next_rng=numeric.restore(folder,previous)
            self.assertEqual(meta['frozen_fallback_asset'],1)
            self.assertEqual(meta['numeric_parent_asset'],2)
            for field in numeric.FIELDS:np.testing.assert_array_equal(getattr(restored,field),getattr(selected,field))
            self.assertEqual(next_rng.getstate(),rng.getstate())
            with self.assertRaisesRegex(ValueError,'SHA'):numeric.restore(folder,full)
