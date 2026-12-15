"""Bounded lossless transport of already aggregate-only residual receipts."""
import base64,binascii,hashlib,json,zlib

SCHEMA='residual-zlib-json-v1'
MAX_RAW=8*1024*1024
UNIT_WIRE=1024*1024
MAX_WIRE=4*1024*1024
PLAIN_LIMIT=1024*1024

class WireLimit(ValueError):pass


def _constant(value):raise ValueError('nonfinite aggregate')


def _pairs(items):
    out={}
    for key,value in items:
        if key in out:raise ValueError('duplicate aggregate key')
        out[key]=value
    return out


def _json(data):
    return json.loads(data,parse_constant=_constant,object_pairs_hook=_pairs)


def _dump(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')


def _limit(limit):
    if type(limit) is not int or not 1<=limit<=MAX_WIRE:raise ValueError('bounded aggregate wire limit')


def pack(value,*,limit):
    """Keep small receipts readable; compress only if needed, without rounding."""
    _limit(limit)
    if not isinstance(value,dict) or value.get('schema')==SCHEMA:raise ValueError('aggregate object required')
    raw=_dump(value)
    if len(raw)>MAX_RAW:raise WireLimit('aggregate raw size cap')
    if len(raw)<=min(limit,PLAIN_LIMIT):return raw
    envelope=dict(schema=SCHEMA,raw_bytes=len(raw),raw_sha256=hashlib.sha256(raw).hexdigest(),
                  payload=base64.b64encode(zlib.compress(raw,level=6)).decode('ascii'))
    data=_dump(envelope)
    if len(data)>limit:raise WireLimit('aggregate compressed wire cap')
    return data


def unpack(data,*,limit):
    """Bound input and decompression; reject trailing streams, nesting and tampering."""
    _limit(limit)
    if not isinstance(data,bytes) or not 0<len(data)<=limit:raise WireLimit('aggregate wire size cap')
    value=_json(data)
    if not isinstance(value,dict):raise ValueError('aggregate object required')
    if value.get('schema')!=SCHEMA:return value
    if set(value)!={'schema','raw_bytes','raw_sha256','payload'}:raise ValueError('exact compression envelope')
    size=value['raw_bytes'];digest=value['raw_sha256'];payload=value['payload']
    if type(size) is not int or not 0<size<=MAX_RAW:raise WireLimit('aggregate raw size cap')
    if not isinstance(digest,str) or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest) or not isinstance(payload,str):raise ValueError('compression identity')
    try:
        compressed=base64.b64decode(payload,validate=True)
        if base64.b64encode(compressed).decode('ascii')!=payload:raise ValueError('noncanonical base64')
        decoder=zlib.decompressobj();raw=decoder.decompress(compressed,size+1)
    except (binascii.Error,zlib.error,UnicodeError):raise ValueError('invalid compression payload') from None
    if len(raw)!=size or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:raise ValueError('incomplete or excess compression payload')
    if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('aggregate digest mismatch')
    result=_json(raw)
    if not isinstance(result,dict) or result.get('schema')==SCHEMA or _dump(result)!=raw:raise ValueError('canonical aggregate required')
    return result
