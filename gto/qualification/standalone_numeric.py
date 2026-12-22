"""Parent-free numeric state, bounded raw shards and immutable publication.

No remote mutation. A numeric snapshot still needs the pinned executable sources
and build; it never needs a parent strategy or a computational checkpoint recipe.
The low-memory reader can inspect/use one requested array without a solver tree.
This is the selected optimizer's numeric state, NOT its off-tree frozen provider
chain. Fresh-bank priors and full-policy serving still need that chain archived.
"""
import hashlib,json,os,random,subprocess,uuid
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from gto.qualification import stream_numeric as stream,public_stream_study as old
from gto.qualification.policy import sha

SCHEMA='standalone-streamed-numeric-v1'

def layout_view(q):
    # json's iterator already understands tuples. Avoid old.layout's recursive
    # duplication of every persistent key and public-history tuple during save.
    ids={};keysets=[];nodes=[]
    for row in q.keys:
        if row is None:nodes.append(-1);continue
        if id(row) not in ids:ids[id(row)]=len(keysets);keysets.append(row)
        nodes.append(ids[id(row)])
    return dict(keysets=keysets,node_keyset=nodes)

def json_chunks(value):
    def scalar(x):
        if isinstance(x,np.generic):return x.item()
        raise TypeError('unsupported checkpoint metadata type')
    encoder=json.JSONEncoder(sort_keys=True,separators=(',',':'),allow_nan=False,
                             default=scalar)
    return (x.encode() for x in encoder.iterencode(value))

def compressed_size(chunks):
    # Count a compressed stream without a raw/compressed temporary file.
    import threading
    p=subprocess.Popen(['zstd','-q','-1','-c'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    errors=[]
    def feed():
        try:
            for chunk in chunks:p.stdin.write(chunk)
        except BaseException as exc:errors.append(exc)
        finally:p.stdin.close()
    worker=threading.Thread(target=feed);worker.start();total=0
    try:
        while block:=p.stdout.read(65536):total+=len(block)
        worker.join()
        if p.wait() or errors:raise ValueError('size compressor failed')
    finally:
        if p.poll() is None:p.kill();p.wait()
        p.stdout.close();worker.join()
    return total

def chunks(array,limit=1048576):
    view=array.view(np.uint8)
    for start in range(0,len(view),limit):yield memoryview(view[start:start+limit])

def measure(q):
    return {f:dict(logical_bytes=getattr(q,f).nbytes,compressed_bytes=compressed_size(chunks(getattr(q,f))),sha256=stream.array_sha(getattr(q,f))) for f in stream.FIELDS}

def save(q,folder,identity,rng,*,reserve=33554432,shard_bytes=1048576):
    folder=Path(folder)
    if folder.exists():raise FileExistsError('immutable standalone snapshot')
    if not 0<shard_bytes<=1048576 or reserve<0:raise ValueError('shard/reserve')
    stream.capacity(folder.parent,shard_bytes+65536,reserve)
    stage=folder.with_name(folder.name+'.UNPUBLISHED-'+uuid.uuid4().hex);stage.mkdir()
    try:
        records=[]
        for field in stream.FIELDS:
            array=getattr(q,field);data=array.view(np.uint8);parts=[]
            for offset in range(0,len(data),shard_bytes):
                block=data[offset:offset+shard_bytes];path=stage/f'{field}-{offset}.raw.zst'
                stream.compressed(path,(memoryview(block),),reserve)
                parts.append(dict(path=path.name,offset=offset,raw_bytes=len(block),sha256=sha(path)))
            records.append(dict(field=field,dtype=array.dtype.str,sha256=stream.array_sha(array),parts=parts))
        meta=dict(identity,schema=SCHEMA,parent_required=False,full_policy_fallback_archived=False,S=q.S,t=q.t,nodes=q.nodes,splits=sorted(q.splits),
                  blocks=[{k:b[k] for k in ('board','weight','stratum')} for b in q.blocks],
                  layout=layout_view(q),rng=old.plain(rng.getstate()),records=records)
        stream.compressed(stage/'identity.json.zst',json_chunks(meta),reserve)
        receipt=dict(schema=SCHEMA,parent_required=False,full_policy_fallback_archived=False,identity_sha256=sha(stage/'identity.json.zst'),
                     t=q.t,S=q.S,compressed_bytes=sum(p.stat().st_size for p in stage.glob('*.zst')))
        with (stage/'receipt.json').open('x') as f:json.dump(receipt,f,sort_keys=True);f.flush();os.fsync(f.fileno())
        fd=os.open(stage,os.O_RDONLY);os.fsync(fd);os.close(fd)
        stream.publish(stage,folder)
        fd=os.open(folder.parent,os.O_RDONLY);os.fsync(fd);os.close(fd)
        return receipt
    except BaseException:
        # Partial output remains explicitly unpublished; never remove old data.
        with (stage/'FAILED.json').open('w') as f:json.dump({'published':False},f)
        raise

def metadata(folder,lib):
    folder=Path(folder);receipt=json.loads((folder/'receipt.json').read_text());path=folder/'identity.json.zst'
    if receipt.get('schema')!=SCHEMA or sha(path)!=receipt['identity_sha256']:raise ValueError('identity/schema SHA')
    p=subprocess.Popen(['zstd','-q','-d','-c',str(path)],stdout=subprocess.PIPE)
    try:
        import io
        from gto.qualification.shared_snapshot import _Reader
        with io.TextIOWrapper(p.stdout,encoding='utf-8') as text:
            meta=_Reader(text,{}).read()
        if p.wait():raise ValueError('identity decompressor')
    finally:
        if p.poll() is None:p.kill();p.wait()
        p.stdout.close()
    if meta.get('schema')!=SCHEMA or meta.get('parent_required') is not False:raise ValueError('standalone schema')
    for path,value in meta['sources'].items():
        if sha(Path(path))!=value:raise ValueError('source SHA')
    if sha(Path(lib._name))!=meta['binary_sha256']:raise ValueError('build SHA')
    if [r['field'] for r in meta['records']]!=list(stream.FIELDS):raise ValueError('numeric fields')
    return meta

def read_array(folder,meta,field,out=None):
    record=next(r for r in meta['records'] if r['field']==field);dtype=np.dtype(record['dtype'])
    if dtype not in (np.dtype('float64'),np.dtype('uint16')):raise ValueError('numeric dtype')
    if out is None:out=np.empty(meta['S'],dtype=dtype)
    if out.shape!=(meta['S'],) or out.dtype!=dtype:raise ValueError('array layout')
    data=out.view(np.uint8);expected=0
    for part in record['parts']:
        path=Path(folder)/part['path']
        if Path(part['path']).name!=part['path'] or sha(path)!=part['sha256'] or part['offset']!=expected:raise ValueError('shard SHA/layout')
        p=subprocess.Popen(['zstd','-q','-d','-c',str(path)],stdout=subprocess.PIPE);start=expected
        try:
            while raw:=p.stdout.read(65536):
                if expected+len(raw)>len(data):raise ValueError('shard overflow')
                data[expected:expected+len(raw)]=np.frombuffer(raw,dtype=np.uint8);expected+=len(raw)
            if p.wait() or expected-start!=part['raw_bytes']:raise ValueError('shard length')
        finally:
            if p.poll() is None:p.kill();p.wait()
            p.stdout.close()
    if expected!=len(data) or stream.array_sha(out)!=record['sha256']:raise ValueError('array SHA')
    return out

def restore(folder,lib):
    """Build once, read directly into allocated arrays; no second numeric copy."""
    from gto.qualification import stream_sampling as ss,public_chance_solver as pcs
    meta=metadata(folder,lib);keysets=[[old.freeze(k) for k in row] for row in meta['layout']['keysets']]
    keys=[None if j<0 else keysets[j] for j in meta['layout']['node_keyset']]
    # Keys carry persistent unobserved rows; numeric rows are filled after build.
    previous=SimpleNamespace(keys=keys,rows=[],t=meta['t'])
    blocks=[dict(pcs.block(lib,b['board'],b['weight']),stratum=b['stratum']) for b in meta['blocks']]
    q=ss.Game(lib,meta['nodes'],blocks,meta['splits'],previous=previous)
    if q.S!=meta['S'] or any(a!=b for a,b in zip(q.keys,keys)):raise ValueError('layout changed')
    for field in stream.FIELDS:read_array(folder,meta,field,getattr(q,field))
    q.initial_average=np.zeros(q.S);q.initial_regret=np.zeros(q.S)
    rng=random.Random();rng.setstate(old.freeze(meta['rng']))
    return q,meta,rng

def archive(q,output,identity,rng,*,max_bytes=536870912):
    """Stream a parent-free tar to a caller-owned sink, without disk staging.

    No upload/auth/API is embedded here. Sink may be a bounded anonymous memfd
    for a separately approved transfer. Raw/encoded per-array buffers <=1MiB.
    """
    import io,tarfile
    class Guard:
        def __init__(self):self.total=0;self.hash=hashlib.sha256()
        def write(self,data):
            if self.total+len(data)>max_bytes:raise OSError(28,'archive RAM/transfer byte cap')
            n=output.write(data)
            if n!=len(data):raise OSError('short archive write')
            self.total+=n;self.hash.update(data);return n
    guard=Guard();records=[]
    with tarfile.open(fileobj=guard,mode='w|') as tar:
        def add(name,raw):
            entry=tarfile.TarInfo(name);entry.size=len(raw);entry.mode=0o600;tar.addfile(entry,io.BytesIO(raw))
        for field in stream.FIELDS:
            array=getattr(q,field);view=array.view(np.uint8);parts=[]
            for offset in range(0,len(view),1048576):
                raw=view[offset:offset+1048576]
                encoded=subprocess.check_output(['zstd','-q','-1','-c'],input=memoryview(raw))
                name=f'{field}-{offset}.raw.zst';add(name,encoded)
                parts.append(dict(path=name,offset=offset,raw_bytes=len(raw),sha256=hashlib.sha256(encoded).hexdigest()))
            records.append(dict(field=field,dtype=array.dtype.str,sha256=stream.array_sha(array),parts=parts))
        meta=dict(identity,schema=SCHEMA,parent_required=False,full_policy_fallback_archived=False,S=q.S,t=q.t,nodes=q.nodes,splits=sorted(q.splits),
                  blocks=[{k:b[k] for k in ('board','weight','stratum')} for b in q.blocks],layout=layout_view(q),
                  rng=old.plain(rng.getstate()),records=records)
        # Metadata output is separately capped. It never spills to disk.
        import threading
        p=subprocess.Popen(['zstd','-q','-1','-c'],stdin=subprocess.PIPE,stdout=subprocess.PIPE);errors=[]
        def feed():
            try:
                for b in json_chunks(meta):p.stdin.write(b)
            except BaseException as e:errors.append(e)
            finally:p.stdin.close()
        worker=threading.Thread(target=feed);worker.start();buffer=io.BytesIO()
        try:
            while b:=p.stdout.read(65536):
                if buffer.tell()+len(b)>16777216:raise OSError(28,'metadata RAM cap')
                buffer.write(b)
            worker.join()
            if p.wait() or errors:raise ValueError('metadata compression')
        finally:
            if p.poll() is None:p.kill();p.wait()
            p.stdout.close();worker.join()
        encoded=buffer.getvalue();add('identity.json.zst',encoded)
        receipt=dict(schema=SCHEMA,parent_required=False,full_policy_fallback_archived=False,identity_sha256=hashlib.sha256(encoded).hexdigest(),t=q.t,S=q.S)
        add('receipt.json',json.dumps(receipt,sort_keys=True).encode())
    return dict(bytes=guard.total,sha256=guard.hash.hexdigest(),parent_required=False,remote_saved=False)
