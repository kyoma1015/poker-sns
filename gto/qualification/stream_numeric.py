"""Bounded-memory XOR/zstd numeric snapshots; no full raw temporary file.

Compatible array records with refine_checkpoint, with atomic directory publish.
Existing checkpoints/parents are never overwritten. A failed stage is retained,
explicitly UNPUBLISHED, for diagnosis; it is never treated as a valid checkpoint.
"""
import hashlib, json, os, shutil, subprocess, threading, uuid
from pathlib import Path
import numpy as np
from gto.qualification import public_stream_study as old
from gto.qualification.policy import sha

FIELDS = ('R', 'A', 'prior', 'visits')


def capacity(folder, incoming, reserve):
    if shutil.disk_usage(folder).free < reserve + incoming:
        raise OSError(28, 'checkpoint capacity guard: retain reserve and old checkpoint')


def compressed(path, chunks, reserve):
    """Feed zstd concurrently; monitor every output chunk before writing."""
    process = subprocess.Popen(['zstd', '-q', '-1', '-c'], stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    errors = []
    def feed():
        try:
            for chunk in chunks: process.stdin.write(chunk)
            process.stdin.close()
        except BaseException as exc:
            errors.append(exc)
            process.stdin.close()
    worker = threading.Thread(target=feed, daemon=True); worker.start()
    try:
        with Path(path).open('xb') as output:
            while block := process.stdout.read(65536):
                capacity(Path(path).parent, len(block), reserve)
                output.write(block)
            output.flush(); os.fsync(output.fileno())
        worker.join(); status = process.wait()
        if status or errors: raise RuntimeError('checkpoint compressor/feed failed')
    finally:
        if process.poll() is None:
            process.kill(); process.wait()
        process.stdout.close(); worker.join()


def ranges(q, parent, field):
    if len(q.nodes) != len(parent.nodes): raise ValueError('same public tree required')
    item = getattr(q, field).dtype.itemsize
    for k, node in enumerate(q.nodes):
        if node['actor'] < 0: continue
        n = len(node['children']); keys = parent.keys[k]
        if q.keys[k][:len(keys)] != keys: raise ValueError('parent key prefix')
        yield q.base[k]*item, parent.base[k]*item, len(keys)*n*item


def array_sha(array):
    h = hashlib.sha256(); view = array.view(np.uint8)
    for i in range(0, len(view), 1048576): h.update(view[i:i+1048576])
    return h.hexdigest()


def publish(stage, folder):
    import ctypes
    libc=ctypes.CDLL(None,use_errno=True)
    if libc.renameat2(-100,os.fsencode(stage),-100,os.fsencode(folder),1):
        code=ctypes.get_errno();raise OSError(code,os.strerror(code),str(folder))


def encode(q, parent, folder, shard_bytes, reserve):
    records = []
    for field in FIELDS:
        array = getattr(q, field); data = array.view(np.uint8)
        if array.dtype != getattr(parent,field).dtype:raise ValueError('parent dtype')
        original = getattr(parent, field).view(np.uint8)
        segments = list(ranges(q, parent, field)); parts = []
        for i in range(0, len(data), shard_bytes):
            end = min(i+shard_bytes, len(data)); base = np.zeros(end-i, dtype=np.uint8)
            for dst, src, length in segments:
                lo, hi = max(i, dst), min(end, dst+length)
                if lo < hi: base[lo-i:hi-i] = original[src+lo-dst:src+hi-dst]
            np.bitwise_xor(data[i:end], base, out=base)
            path = folder/f'{field}-{i}.xor.zst'
            capacity(folder, len(base)+65536, reserve)
            compressed(path, (memoryview(base),), reserve)
            parts.append(dict(path=path.name, offset=i, raw_bytes=len(base), sha256=sha(path)))
        records.append(dict(field=field, dtype=array.dtype.str, sha256=array_sha(array), parts=parts))
    return records


def save(q, parent, folder, identity, rng, *, shard_bytes=1048576, reserve=33554432):
    folder = Path(folder)
    if folder.exists(): raise FileExistsError('immutable numeric checkpoint')
    if not 0 < shard_bytes <= 4000000 or reserve < 0: raise ValueError('shard/reserve budget')
    folder.parent.mkdir(parents=True, exist_ok=True)
    capacity(folder.parent, shard_bytes+65536, reserve)
    stage = folder.with_name(folder.name+'.UNPUBLISHED-'+uuid.uuid4().hex)
    stage.mkdir()
    try:
        records = encode(q, parent, stage, shard_bytes, reserve)
        meta = dict(identity, records=records, S=q.S, t=q.t,
                    blocks=[{k:b[k] for k in ('board','weight','stratum')} for b in q.blocks],
                    layout=old.layout(q), rng=old.plain(rng.getstate()),
                    logical_array_bytes=sum(getattr(q,f).nbytes for f in FIELDS))
        encoder = json.JSONEncoder(sort_keys=True, separators=(',',':'), allow_nan=False)
        compressed(stage/'identity.json.zst', (x.encode() for x in encoder.iterencode(meta)), reserve)
        receipt = dict(identity_sha256=sha(stage/'identity.json.zst'), t=q.t, S=q.S,
                       logical_array_bytes=meta['logical_array_bytes'],
                       compressed_array_bytes=sum(p.stat().st_size for p in stage.glob('*.zst')),
                       schema='streamed-xor-numeric-v1', numeric_shards_saved=True)
        with (stage/'receipt.json').open('x') as out:
            json.dump(receipt,out,sort_keys=True); out.flush(); os.fsync(out.fileno())
        fd=os.open(stage,os.O_RDONLY);os.fsync(fd);os.close(fd)
        # Dedicated task owns publication; refuse overwriting any published state.
        if folder.exists(): raise FileExistsError('checkpoint appeared during save')
        publish(stage,folder)
        fd=os.open(folder.parent,os.O_RDONLY);os.fsync(fd);os.close(fd)
        return receipt
    except BaseException:
        # Failure evidence stays on disk; no old artifacts or partial shards deleted.
        with (stage/'FAILED.json').open('w') as out:
            json.dump(dict(published=False,old_checkpoint_untouched=True),out)
        raise


def decode(q, parent, folder, meta):
    """Fill one array at a time, XOR small decoded blocks directly into it."""
    for record in meta['records']:
        field=record['field']; out=np.zeros(q.S,dtype=record['dtype']); data=out.view(np.uint8)
        setattr(q,field,out)
        original=getattr(parent,field).view(np.uint8)
        for dst,src,length in ranges(q,parent,field):data[dst:dst+length]=original[src:src+length]
        expected=0
        for part in record['parts']:
            path=Path(folder)/part['path']
            if Path(part['path']).name!=part['path'] or sha(path)!=part['sha256']:raise ValueError('shard path/SHA')
            if part['offset']!=expected:raise ValueError('noncontiguous shard')
            p=subprocess.Popen(['zstd','-q','-d','-c',str(path)],stdout=subprocess.PIPE)
            try:
                start=expected
                while raw:=p.stdout.read(65536):
                    if expected+len(raw)>len(data):raise ValueError('shard overflow')
                    data[expected:expected+len(raw)]^=np.frombuffer(raw,dtype=np.uint8);expected+=len(raw)
                if p.wait():raise ValueError('decompressor failed')
                if 'raw_bytes' in part and expected-start!=part['raw_bytes']:raise ValueError('shard length')
            finally:
                if p.poll() is None:p.kill();p.wait()
                p.stdout.close()
        if expected!=len(data) or array_sha(out)!=record['sha256']:raise ValueError('reconstructed array SHA')
        setattr(q,field,out)


def restore(folder,parent):
    """Reuse existing validated layout/game restoration with streamed decoder."""
    # Avoid monkeypatching a frozen module/global decoder, including other agents.
    import random
    from types import SimpleNamespace
    folder=Path(folder);receipt=json.loads((folder/'receipt.json').read_text());path=folder/'identity.json.zst'
    if sha(path)!=receipt['identity_sha256']:raise ValueError('identity SHA')
    meta=json.loads(subprocess.check_output(['zstd','-q','-d','-c',str(path)]))
    for path,value in meta['sources'].items():
        if sha(Path(path))!=value:raise ValueError('source SHA')
    if sha(Path(parent.lib._name))!=meta['binary_sha256']:raise ValueError('build SHA')
    keys=[[old.freeze(k) for k in row] for row in meta['layout']['keysets']]
    keys=[None if j<0 else keys[j] for j in meta['layout']['node_keyset']];base=[];S=0
    for k,n in enumerate(meta['nodes']):base.append(S);S+=0 if n['actor']<0 else len(keys[k])*len(n['children'])
    if S!=meta['S']:raise ValueError('layout S')
    stub=SimpleNamespace(S=S,keys=keys,base=base,nodes=meta['nodes'],t=meta['t'],
                         rows=[(base[k],len(keys[k]),len(n['children']),k) for k,n in enumerate(meta['nodes']) if n['actor']>=0])
    decode(stub,parent,folder,meta)
    from gto.qualification.public_chance_solver import block
    from gto.qualification.stream_sampling import Game
    blocks=[dict(block(parent.lib,b['board'],b['weight']),stratum=b['stratum']) for b in meta['blocks']]
    q=Game(parent.lib,meta['nodes'],blocks,meta['splits'],previous=stub)
    q.initial_average=np.zeros(q.S);q.initial_regret=np.zeros(q.S)
    if q.S!=S:raise ValueError('unexpected restored infosets')
    rng=random.Random();rng.setstate(old.freeze(meta['rng']));return q,meta,rng
