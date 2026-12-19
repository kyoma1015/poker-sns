"""Bounded lossless transport of already aggregate-only residual receipts."""
import base64,binascii,hashlib,json,lzma,zlib

SCHEMA='residual-zlib-json-v1'
XZ_SCHEMA='residual-xz-json-v1'
SCHEMAS=(SCHEMA,XZ_SCHEMA)
# A separate bounded codec gives the seven-look receipts more wire headroom.
# Keep legacy decoding, raw SHA, exact JSON and all existing byte caps.
XZ_PRESET=3
XZ_MEMLIMIT=32*1024*1024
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
    if not isinstance(value,dict) or value.get('schema') in SCHEMAS:raise ValueError('aggregate object required')
    raw=_dump(value)
    if len(raw)>MAX_RAW:raise WireLimit('aggregate raw size cap')
    if len(raw)<=min(limit*3//4,PLAIN_LIMIT):return raw
    envelope=dict(schema=SCHEMA,raw_bytes=len(raw),raw_sha256=hashlib.sha256(raw).hexdigest(),
                  payload=base64.b64encode(zlib.compress(raw,level=6)).decode('ascii'))
    data=_dump(envelope)
    # Avoid additional compression CPU for already comfortable receipts.
    # When the legacy representation is close to the wire cap, compare a
    # bounded dictionary codec; use it only if it is strictly smaller.
    if len(data)>limit*3//4:
        alternative=_dump(dict(envelope,schema=XZ_SCHEMA,payload=base64.b64encode(lzma.compress(raw,format=lzma.FORMAT_XZ,preset=XZ_PRESET)).decode('ascii')))
        if len(alternative)<len(data):data=alternative
    if len(raw)<=min(limit,PLAIN_LIMIT) and len(raw)<len(data):return raw
    if len(data)>limit:raise WireLimit('aggregate compressed wire cap')
    return data


def unpack(data,*,limit):
    """Bound input and decompression; reject trailing streams, nesting and tampering."""
    _limit(limit)
    if not isinstance(data,bytes) or not 0<len(data)<=limit:raise WireLimit('aggregate wire size cap')
    value=_json(data)
    if not isinstance(value,dict):raise ValueError('aggregate object required')
    if value.get('schema') not in SCHEMAS:return value
    if set(value)!={'schema','raw_bytes','raw_sha256','payload'}:raise ValueError('exact compression envelope')
    size=value['raw_bytes'];digest=value['raw_sha256'];payload=value['payload']
    if type(size) is not int or not 0<size<=MAX_RAW:raise WireLimit('aggregate raw size cap')
    if not isinstance(digest,str) or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest) or not isinstance(payload,str):raise ValueError('compression identity')
    try:
        compressed=base64.b64decode(payload,validate=True)
        if base64.b64encode(compressed).decode('ascii')!=payload:raise ValueError('noncanonical base64')
        if value['schema']==SCHEMA:
            decoder=zlib.decompressobj();raw=decoder.decompress(compressed,size+1)
            trailing=decoder.unused_data or decoder.unconsumed_tail
        else:
            decoder=lzma.LZMADecompressor(format=lzma.FORMAT_XZ,memlimit=XZ_MEMLIMIT)
            raw=decoder.decompress(compressed,max_length=size+1)
            trailing=decoder.unused_data
    except (binascii.Error,zlib.error,lzma.LZMAError,UnicodeError,EOFError):raise ValueError('invalid compression payload') from None
    if len(raw)!=size or not decoder.eof or trailing:raise ValueError('incomplete or excess compression payload')
    if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('aggregate digest mismatch')
    result=_json(raw)
    if not isinstance(result,dict) or result.get('schema') in SCHEMAS or _dump(result)!=raw:raise ValueError('canonical aggregate required')
    return result
