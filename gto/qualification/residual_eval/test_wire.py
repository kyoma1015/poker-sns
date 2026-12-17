"""Lossless wire regression for oversized exact public aggregate strings."""
import base64,hashlib,json,lzma,random,unittest,zlib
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

    def test_raise_unit_and_seed_cross_previous_compressed_caps(self):
        rng=random.Random(120)
        units=[dict(status='COMPLETED',cells={k:dict(report=dict(aggregate=rng.randbytes(75000).hex())) for k in ('AA','AKs','72o','K7s')}) for _ in range(3)]
        for unit in units:
            with self.assertRaises(wire.WireLimit):wire.pack(unit,limit=262144)
            data=wire.pack(unit,limit=wire.UNIT_WIRE)
            self.assertEqual(wire.unpack(data,limit=wire.UNIT_WIRE),unit)
        seed=dict(reports=units,formal_pass=False)
        with self.assertRaises(wire.WireLimit):wire.pack(seed,limit=1024*1024-4096)
        data=wire.pack(seed,limit=wire.MAX_WIRE-4096)
        self.assertEqual(json.loads(data)['schema'],wire.SCHEMA)
        self.assertEqual(wire.unpack(data,limit=wire.MAX_WIRE-4096),seed)
        self.assertLessEqual(len(data),wire.MAX_WIRE-4096)

    def test_xz_fallback_preserves_large_exact_aggregate_with_existing_cap(self):
        # Long repeated exact decimal strings exceed zlib's sliding window,
        # mirroring the large rational moments in the seven-look receipts.
        rng=random.Random(8120)
        pieces=[''.join(str(rng.randrange(10)) for _ in range(16000)) for _ in range(5)]
        value=dict(cells={str(i):dict(curve=[dict(estimate=x,interval=[x,x]) for x in pieces]) for i in range(6)})
        raw=wire._dump(value)
        legacy=wire._dump(dict(schema=wire.SCHEMA,raw_bytes=len(raw),raw_sha256=hashlib.sha256(raw).hexdigest(),
            payload=base64.b64encode(zlib.compress(raw,6)).decode()))
        limit=len(legacy)*3//4
        self.assertLess(limit,wire.UNIT_WIRE)
        data=wire.pack(value,limit=limit)
        self.assertEqual(json.loads(data)['schema'],wire.XZ_SCHEMA)
        self.assertLess(len(data),len(legacy))
        self.assertEqual(wire.unpack(data,limit=limit),value)
        self.assertEqual(wire.unpack(legacy,limit=wire.UNIT_WIRE),value)

    def test_xz_bounded_decoder_rejects_tampering_expansion_and_nested_envelope(self):
        raw=wire._dump(dict(status='COMPLETED',payload='x'*80000))
        compressed=lzma.compress(raw,preset=3)
        env=dict(schema=wire.XZ_SCHEMA,raw_bytes=len(raw),raw_sha256=hashlib.sha256(raw).hexdigest(),
            payload=base64.b64encode(compressed).decode())
        self.assertEqual(wire.unpack(wire._dump(env),limit=wire.UNIT_WIRE),json.loads(raw))
        for update in (dict(raw_bytes=32),dict(raw_bytes=wire.MAX_RAW+1),dict(raw_sha256='0'*64),dict(extra=True),
            dict(payload=base64.b64encode(compressed[:-1]).decode()),
            dict(payload=base64.b64encode(compressed+lzma.compress(b'{}')).decode()),
            dict(payload=base64.b64encode(lzma.compress(raw,preset=9)).decode())):
            with self.subTest(update=list(update)),self.assertRaises(ValueError):
                wire.unpack(wire._dump(dict(env,**update)),limit=wire.UNIT_WIRE)
        nested=wire._dump(env)
        env.update(raw_bytes=len(nested),raw_sha256=hashlib.sha256(nested).hexdigest(),payload=base64.b64encode(lzma.compress(nested)).decode())
        with self.assertRaises(ValueError):wire.unpack(wire._dump(env),limit=wire.UNIT_WIRE)
        with self.assertRaises(ValueError):wire.pack(dict(schema=wire.XZ_SCHEMA),limit=1024)

    def test_real_pipe_legacy_and_raise_bounds(self):
        import os,struct,time,threading
        from gto.qualification import nonterminal_live_eval as transport
        payload=b'x'*(300*1024)
        fd,writer=os.pipe()
        def send():
            with os.fdopen(writer,'wb') as f:f.write(struct.pack('!i',len(payload))+payload)
        worker=threading.Thread(target=send);worker.start()
        try:self.assertEqual(transport._receive_frame(fd,time.monotonic()+5,max_reply=wire.UNIT_WIRE),payload)
        finally:os.close(fd);worker.join(5)
        self.assertFalse(worker.is_alive())
        for size,kwargs in ((len(payload),{}),(wire.UNIT_WIRE+1,dict(max_reply=wire.UNIT_WIRE))):
            fd,writer=os.pipe()
            try:
                os.write(writer,struct.pack('!i',size))
                with self.assertRaises(ValueError):transport._receive_frame(fd,time.monotonic()+1,**kwargs)
            finally:os.close(fd);os.close(writer)

    def test_real_capture_legacy_and_residual_bounds(self):
        import os,sys
        from gto.qualification import approved_nonterminal_eval as capture
        command=[sys.executable,'-c','import sys;sys.stdout.buffer.write(b"x"*(1024*1024+64))']
        env={'PATH':os.environ['PATH']}
        with self.assertRaises(capture.gate.Blocked):capture.offline_process(command,env,seconds=5)
        self.assertEqual(len(capture.offline_process(command,env,seconds=5,max_capture=wire.MAX_WIRE)),1024*1024+64)
        with self.assertRaises(ValueError):capture.offline_process(command,env,max_capture=wire.MAX_WIRE+1)

if __name__=='__main__':unittest.main()
