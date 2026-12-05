import gzip,json,tempfile,unittest
from pathlib import Path
from gto.qualification import shared_snapshot as s


class SharedSnapshot(unittest.TestCase):
    def test_original_digest_values_and_shared_keys(self):
        from gto.qualification.native_mccfr import digest
        key=json.dumps({'own':[1,2],'history':list(range(100))})
        state={'R':{key:[1.,2.]},'A':{key:[3.,4.]},'lazy':{key:{'parent':[key,0]}}}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'cp.json.gz';p.write_bytes(gzip.compress(json.dumps(state).encode()))
            raw=json.loads(gzip.decompress(p.read_bytes()));shared=s.load(p)
            self.assertEqual(raw,shared);self.assertEqual(digest(raw),digest(shared))
            k=next(iter(shared['R']));self.assertIs(k,next(iter(shared['A'])))
            self.assertIs(k,shared['lazy'][k]['parent'][0]);self.assertLess(s.size(shared),s.size(raw))

    def test_stream_boundaries_scalars_and_malformed(self):
        import io
        raw={'日本語\\\"':['x'*300,1.234e-50,-123,True,False,None,[],{}], 'n':1e100}
        text=json.dumps(raw,ensure_ascii=False)
        for chunk in (1,2,7,64):self.assertEqual(raw,s._Reader(io.StringIO(text),{},chunk).read())
        for text in ('[1,]','{"a":}','{"a" 1}','[1e','{} true','{"a":1,}','[', '1eX'):
            with self.assertRaises(ValueError):s._Reader(io.StringIO(text),{},2).read()
