"""Lossless wire regression for oversized exact public aggregate strings."""
import base64,hashlib,json,random,unittest,zlib
from fractions import Fraction
from gto.qualification.residual_eval import wire


class Wire(unittest.TestCase):
    def large(self):
        rng=random.Random(120)
        denominator=(1<<12000)-1
        cells={}
        for label in ('AA','AKs','72o','K7s'):
            curve=[]
            for n in (64,128,256):
                x=Fraction(rng.getrandbits(11999),denominator)
                point=dict(n=n,estimate=str(x),interval=[str(-x),str(x)],interval_width=str(2*x),residual_mass=str(x))
                curve.append(point)
            cells[label]=dict(report=dict(curve=curve,result=curve[-1]),formal_precision_cells=0)
        return dict(status='COMPLETED',cells=cells,formal_pass=False)

    def test_exact_large_receipt_crosses_original_cap(self):
        original=self.large();raw=wire._dump(original)
        self.assertGreater(len(raw),262144)
        encoded=wire.pack(original,limit=262144)
        self.assertEqual(json.loads(encoded)['schema'],wire.SCHEMA)
        self.assertEqual(wire.unpack(encoded,limit=262144),original)
        self.assertLessEqual(len(encoded),262144)

    def test_small_legacy_receipt_remains_plain(self):
        value=dict(status='COMPLETED',formal_pass=False)
        data=wire.pack(value,limit=1024)
        self.assertEqual(json.loads(data),value);self.assertEqual(wire.unpack(data,limit=1024),value)

    def test_three_large_units_fit_outer_capture(self):
        value=dict(reports=[self.large() for _ in range(3)],formal_pass=False)
        data=wire.pack(value,limit=wire.MAX_WIRE-4096)
        self.assertEqual(wire.unpack(data,limit=wire.MAX_WIRE-4096),value)

    def test_tampering_and_trailing_stream_rejected(self):
        data=wire.pack(self.large(),limit=262144);envelope=json.loads(data)
        for update in (dict(raw_bytes=envelope['raw_bytes']-1),dict(raw_sha256='0'*64),dict(payload='!'),dict(extra=True),dict(payload=base64.b64encode(base64.b64decode(envelope['payload'])+zlib.compress(b'{}')).decode())):
            with self.subTest(update=list(update)),self.assertRaises(ValueError):wire.unpack(wire._dump(dict(envelope,**update)),limit=262144)

    def test_expansion_cap_before_decompression(self):
        raw=b' '*(wire.MAX_RAW+1);envelope=dict(schema=wire.SCHEMA,raw_bytes=len(raw),raw_sha256=hashlib.sha256(raw).hexdigest(),payload=base64.b64encode(zlib.compress(raw)).decode())
        with self.assertRaises(wire.WireLimit):wire.unpack(wire._dump(envelope),limit=262144)
        envelope['raw_bytes']=32
        with self.assertRaises(ValueError):wire.unpack(wire._dump(envelope),limit=262144)

    def test_nonfinite_duplicate_and_nested_refused(self):
        for data in (b'{"x":NaN}',b'{"x":1,"x":2}',b'[]'):
            with self.subTest(data=data),self.assertRaises(ValueError):wire.unpack(data,limit=1024)
        with self.assertRaises(ValueError):wire.pack(dict(x=float('inf')),limit=1024)
        with self.assertRaises(ValueError):wire.pack(dict(schema=wire.SCHEMA),limit=1024)

    def test_no_truncation_if_wire_limit_unachievable(self):
        with self.assertRaises(wire.WireLimit):wire.pack(self.large(),limit=128)

if __name__=='__main__':unittest.main()
