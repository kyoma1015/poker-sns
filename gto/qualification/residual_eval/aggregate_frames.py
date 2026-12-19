"""Isolated aggregate JSON transport candidate, NOT current runtime protocol.

Preserves the current sorted/default-separator canonical JSON byte-for-byte.
No Fraction approximation, checkpoint codec, evaluation or IO. A checksum is
not authentication: caller supplies the trusted canonical SHA and must still
run the existing exact cell/source/digest/plan validator after decoding.
"""
import hashlib,json,math,re,struct,zlib
from dataclasses import dataclass

MAGIC=b'GTOAGG1\0';HEADER=struct.Struct('!8sIIQQI32s32s')
FIELDS={'status','cells','response_rows','expanded_public_nodes','unresolved_leaves','physical_fallback_used','inner_status','source_identity','array_rng_verified_in_child','cpu_seconds','verification_cpu_seconds','evaluation_cpu_seconds','wall_seconds','peak_RSS_KiB','RSS_scope','timeout_stage','absolute_budget_seconds','cleanup_reserve_seconds'}
CELL_FIELDS={'status','interval','reach_mass','resolved_mass','residual_mass','mass_partition_verified','interval_width','EV'}
SOURCE_FIELDS={'policy_digest','source_SHA','native_SHA','game','public_prefix','forced_native_action','native_legal_actions','work_priority','max_seconds','time_budget_scope'}

@dataclass(frozen=True)
class Limits:
    # These are prototype-specific limits. They DO NOT alter MAX_REPLY or the
    # currently approved one-frame worker or its one-MiB capture.
    frame_bytes:int=65536
    decoded_bytes:int=1048576
    compressed_bytes:int=1048576
    frames:int=32
    def check(self):
        if any(type(v) is not int or v<=0 for v in vars(self).values()) or not HEADER.size<self.frame_bytes<=262144:raise ValueError('explicit bounded transport limits')


def _shape(value):
    if not isinstance(value,dict) or not {'status','cells'}<=set(value) or set(value)-FIELDS:raise ValueError('aggregate unit fields only')
    cells=value['cells']
    if cells is not None:
        if not isinstance(cells,dict) or len(cells)>169:raise ValueError('bounded aggregate class map')
        for label,c in cells.items():
            if not isinstance(label,str) or not re.fullmatch(r'[2-9TJQKA]{2}[so]?',label) or not isinstance(c,dict) or set(c)!=CELL_FIELDS:raise ValueError('aggregate cell shape')
            for key,v in c.items():
                if key=='status':
                    if v not in {'ZERO_ACTUAL_REACH','ZERO_COUNTERFACTUAL_MASS','EXACT_TERMINAL_SUM','UNRESOLVED_CONTINUATION','CALLER_CONTINUATION_INTERVAL'}:raise ValueError('cell status')
                elif key=='mass_partition_verified':
                    if v is not None and type(v) is not bool:raise ValueError('partition flag')
                elif key=='interval':
                    if v is not None and (not isinstance(v,list) or len(v)!=2):raise ValueError('interval shape')
                    for s in v or []:_fraction_string(s)
                elif v is not None:_fraction_string(v)
    for key,v in value.items():
        if key=='cells':continue
        if key=='source_identity':
            if v is None:continue
            if not isinstance(v,dict) or set(v)!=SOURCE_FIELDS:raise ValueError('public source fields only')
            game=v['game']
            if not isinstance(game,dict) or set(game)!={'schema','stacks','rules','fixture'} or game['stacks']!=[100,100] or game['fixture'] is not None:raise ValueError('public HU game metadata')
            if not isinstance(game['rules'],dict) or any(not _scalar(x) for x in game['rules'].values()):raise ValueError('scalar rule metadata')
            for name in ('public_prefix','native_legal_actions'):
                if not isinstance(v[name],list) or len(v[name])>1024 or any(type(x) is not int for x in v[name]):raise ValueError('public action vector')
            for name,x in v.items():
                if name not in ('game','public_prefix','native_legal_actions') and not _scalar(x):raise ValueError('scalar source metadata')
        elif not _scalar(v):raise ValueError('scalar aggregate metadata only')


def _fraction_string(v):
    if not isinstance(v,str) or len(v)>32768 or not re.fullmatch(r'-?\d+(?:/[1-9]\d*)?',v):raise ValueError('bounded exact rational string')


def _scalar(v):
    return v is None or type(v) is bool or type(v) is int and abs(v)<=2**63 or type(v) is float and math.isfinite(v) or type(v) is str and len(v)<=2048


def canonical(value):
    _shape(value)
    return json.dumps(value,sort_keys=True,allow_nan=False).encode()


def encode(value,limits=Limits()):
    limits.check();raw=canonical(value)
    if not 0<len(raw)<=limits.decoded_bytes:raise ValueError('decoded byte cap')
    compressed=zlib.compress(raw,6)
    if not 0<len(compressed)<=limits.compressed_bytes:raise ValueError('compressed byte cap')
    size=limits.frame_bytes-HEADER.size;count=(len(compressed)+size-1)//size
    if count>limits.frames:raise ValueError('frame count cap')
    a=hashlib.sha256(raw).digest();b=hashlib.sha256(compressed).digest();out=[]
    for i in range(count):
        part=compressed[i*size:(i+1)*size]
        out.append(HEADER.pack(MAGIC,i,count,len(raw),len(compressed),len(part),a,b)+part)
    return dict(canonical_SHA=a.hex(),canonical_bytes=len(raw),compressed_bytes=len(compressed),frames=count,total_frame_bytes=sum(map(len,out))),tuple(out)


def _duplicates(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('duplicate JSON key')
        out[k]=v
    return out


def decode(frames,*,expected_sha,limits=Limits()):
    limits.check()
    if not isinstance(expected_sha,str) or not re.fullmatch(r'[0-9a-f]{64}',expected_sha):raise ValueError('trusted canonical SHA required')
    parts=[];identity=None;count=0
    for frame in frames:
        if type(frame) is not bytes or not HEADER.size<len(frame)<=limits.frame_bytes:raise ValueError('bounded complete frame')
        magic,index,n,rawsize,compressedsize,length,a,b=HEADER.unpack(frame[:HEADER.size])
        info=(n,rawsize,compressedsize,a,b)
        if magic!=MAGIC or index!=count or count>=limits.frames:raise ValueError('frame order/version/count')
        if identity is None:
            identity=info;size=limits.frame_bytes-HEADER.size
            if not 0<rawsize<=limits.decoded_bytes or not 0<compressedsize<=limits.compressed_bytes or not 0<n<=limits.frames or n!=(compressedsize+size-1)//size or a.hex()!=expected_sha:raise ValueError('bounded manifest and SHA')
        if info!=identity or count>=n or length!=len(frame)-HEADER.size or length!=min(size,compressedsize-count*size):raise ValueError('frame manifest/length mismatch')
        parts.append(frame[HEADER.size:]);count+=1
    if identity is None or count!=identity[0]:raise ValueError('missing/partial frame sequence')
    n,rawsize,compressedsize,a,b=identity;compressed=b''.join(parts)
    if len(compressed)!=compressedsize or hashlib.sha256(compressed).digest()!=b:raise ValueError('compressed SHA mismatch')
    try:
        decompressor=zlib.decompressobj();raw=decompressor.decompress(compressed,rawsize+1)
    except zlib.error:raise ValueError('invalid compressed stream') from None
    # Never unbounded flush(), including concatenated streams or zip bombs.
    if len(raw)!=rawsize or not decompressor.eof or decompressor.unused_data or decompressor.unconsumed_tail:raise ValueError('truncated/trailing/oversized decompression')
    if hashlib.sha256(raw).digest()!=a:raise ValueError('canonical SHA mismatch')
    try:value=json.loads(raw,object_pairs_hook=_duplicates,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
    except (ValueError,UnicodeError,RecursionError):raise ValueError('strict aggregate JSON') from None
    if canonical(value)!=raw:raise ValueError('noncanonical JSON')
    return value


@dataclass(frozen=True)
class PartitionBudget:
    # Global work limits are separate from per-chunk limits. Defaults preserve
    # a one-MiB total ceiling; labels/chunks never silently enlarge that ceiling.
    decoded_bytes:int=1048576
    compressed_bytes:int=1048576
    frame_bytes:int=1048576
    parts:int=32
    frames:int=64
    def check(self):
        if any(type(v) is not int or v<=0 for v in vars(self).values()) or self.parts>169:raise ValueError('explicit bounded partition budget')


def _json(value):return json.dumps(value,sort_keys=True,allow_nan=False).encode()

def _labels(labels):
    labels=tuple(labels)
    if not labels or len(labels)>169 or any(not isinstance(k,str) for k in labels) or len(set(labels))!=len(labels):raise ValueError('complete unique expected labels')
    return tuple(sorted(labels))


def encode_partition(value,*,expected_labels,limits=Limits(),budget=PartitionBudget()):
    """Split ONE already-computed aggregate, never repeat the evaluation.

    Only transport segmentation changes. The complete canonical object has one
    trusted SHA. Full source/digest/plan/cell verification remains a caller duty.
    """
    limits.check();budget.check();labels=_labels(expected_labels);raw=canonical(value)
    if not isinstance(value['cells'],dict) or set(value['cells'])!=set(labels):raise ValueError('full label coverage before partition')
    if len(raw)>budget.decoded_bytes:raise ValueError('global decoded byte budget')
    meta={k:v for k,v in value.items() if k!='cells'};groups=[];current={}
    empty_bytes=len(canonical(dict(meta,cells={})));current_bytes=empty_bytes
    for label in labels:
        # Each exact cell is serialized once for sizing; do not reserialize all
        # earlier cells at every label or repeat any private integration.
        entry=len(_json({label:value['cells'][label]}))-2
        added=entry+(2 if current else 0)
        if current_bytes+added>limits.decoded_bytes:
            if not current:raise ValueError('single cell exceeds chunk decoded cap')
            groups.append(current);current={};current_bytes=empty_bytes;added=entry
            if current_bytes+added>limits.decoded_bytes:raise ValueError('single cell exceeds chunk decoded cap')
        current[label]=value['cells'][label];current_bytes+=added
    if current:groups.append(current)
    if len(groups)>budget.parts:raise ValueError('partition count budget')
    chunks=[];payload=[];totals=[0,0,0,0]
    for i,cells in enumerate(groups):
        manifest,frames=encode(dict(meta,cells=cells),limits)
        totals=[a+b for a,b in zip(totals,(manifest['canonical_bytes'],manifest['compressed_bytes'],manifest['total_frame_bytes'],manifest['frames']))]
        if any(a>b for a,b in zip(totals,(budget.decoded_bytes,budget.compressed_bytes,budget.frame_bytes,budget.frames))):raise ValueError('global partition work budget')
        chunks.append(dict(index=i,labels=sorted(cells),**manifest));payload.append(frames)
    manifest=dict(schema='gto-aggregate-partitions-v1',canonical_SHA=hashlib.sha256(raw).hexdigest(),canonical_bytes=len(raw),
        metadata_SHA=hashlib.sha256(_json(meta)).hexdigest(),labels=list(labels),chunks=chunks,
        total_decoded_work_bytes=totals[0],total_compressed_bytes=totals[1],total_frame_bytes=totals[2],total_frames=totals[3])
    if len(_json(manifest))>1048576:raise ValueError('partition manifest byte cap')
    return manifest,tuple(payload)


def decode_partition(manifest,payload,*,expected_sha,expected_labels,limits=Limits(),budget=PartitionBudget()):
    limits.check();budget.check();labels=_labels(expected_labels)
    if not isinstance(expected_sha,str) or not re.fullmatch(r'[0-9a-f]{64}',expected_sha):raise ValueError('trusted full aggregate SHA required')
    keys={'schema','canonical_SHA','canonical_bytes','metadata_SHA','labels','chunks','total_decoded_work_bytes','total_compressed_bytes','total_frame_bytes','total_frames'}
    if not isinstance(manifest,dict) or set(manifest)!=keys or manifest['schema']!='gto-aggregate-partitions-v1' or manifest['canonical_SHA']!=expected_sha or manifest['labels']!=list(labels):raise ValueError('complete partition identity')
    if len(_json(manifest))>1048576 or not isinstance(manifest['chunks'],list) or not 0<len(manifest['chunks'])<=budget.parts:raise ValueError('bounded partition manifest')
    for key,cap in [('canonical_bytes',budget.decoded_bytes),('total_decoded_work_bytes',budget.decoded_bytes),('total_compressed_bytes',budget.compressed_bytes),('total_frame_bytes',budget.frame_bytes),('total_frames',budget.frames)]:
        if type(manifest[key]) is not int or not 0<manifest[key]<=cap:raise ValueError('declared global partition budget')
    allcells={};meta=None;totals=[0,0,0,0];count=0
    for frames in payload:
        if count>=len(manifest['chunks']):raise ValueError('trailing partition')
        chunk=manifest['chunks'][count]
        if not isinstance(chunk,dict) or set(chunk)!={'index','labels','canonical_SHA','canonical_bytes','compressed_bytes','frames','total_frame_bytes'} or type(chunk['index']) is not int or chunk['index']!=count:raise ValueError('partition order/shape')
        if not isinstance(frames,(tuple,list)) or len(frames)>limits.frames:raise ValueError('bounded frame tuple')
        value=decode(frames,expected_sha=chunk['canonical_SHA'],limits=limits);current={k:v for k,v in value.items() if k!='cells'}
        cells=value['cells']
        if not isinstance(cells,dict) or not cells or sorted(cells)!=chunk['labels'] or any(k in allcells or k not in labels for k in cells):raise ValueError('duplicate/missing/unexpected chunk labels')
        if hashlib.sha256(_json(current)).hexdigest()!=manifest['metadata_SHA'] or meta is not None and _json(current)!=_json(meta):raise ValueError('mixed context/source metadata')
        meta=current;actual=(len(canonical(value)),sum(len(f)-HEADER.size for f in frames),sum(map(len,frames)),len(frames))
        if list(actual)!=[chunk['canonical_bytes'],chunk['compressed_bytes'],chunk['total_frame_bytes'],chunk['frames']]:raise ValueError('partition size/count mismatch')
        totals=[a+b for a,b in zip(totals,actual)]
        if any(a>b for a,b in zip(totals,(budget.decoded_bytes,budget.compressed_bytes,budget.frame_bytes,budget.frames))):raise ValueError('global partition work budget')
        allcells.update(cells);count+=1
    if count!=len(manifest['chunks']) or set(allcells)!=set(labels):raise ValueError('incomplete partition coverage')
    if totals!=[manifest[k] for k in ('total_decoded_work_bytes','total_compressed_bytes','total_frame_bytes','total_frames')]:raise ValueError('partition work totals mismatch')
    result=dict(meta,cells=allcells);raw=canonical(result)
    if len(raw)!=manifest['canonical_bytes'] or hashlib.sha256(raw).hexdigest()!=expected_sha:raise ValueError('full canonical partition SHA mismatch')
    return result
