"""Existing XOR/zstd encoding against an exactly reconstructed warm basis.
Original full numeric files remain LOCAL, untouched. Compact numeric bytes,
original metadata and exact re-encoding receipts are suitable for Git recovery.
"""
import argparse, gc, hashlib, json, os, subprocess, time
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from gto.qualification import batch_release as study, support_warm_study as warm, refine_checkpoint as cp
from gto.qualification.policy import sha
from gto.qualification.evaluate import atomic


def basis(seed):
    q,parent,identity,_,rules,native,m=warm.restore(seed);actions=json.load(open(study.ROOT/str(seed)/'rank.json'))['selected'];n,teacher,_=study.expand(q,parent,identity,rules,actions)
    base=SimpleNamespace(**{f:getattr(n,f) for f in ('lib','nodes','keys','base','R','A','prior','visits','S')})
    del n,q,parent,teacher;gc.collect();return base


def restore(seed):
    base=basis(seed);return cp.restore(study.ROOT/str(seed)/'final'/'batch-compact',base)


def run(seed):
    root=study.ROOT/str(seed)/'final';out=root/'batch-compact';raw=root/'batch-numeric'
    if out.exists():raise FileExistsError('immutable compact numeric evidence')
    begin=time.process_time();base=basis(seed);meta=json.loads(subprocess.check_output(['zstd','-q','-d','-c',str(raw/'identity.json.zst')]))
    zero=SimpleNamespace(lib=base.lib,nodes=base.nodes,keys=[None if n['actor']<0 else [] for n in base.nodes],base=[0]*len(base.nodes),R=np.zeros(0),A=np.zeros(0),prior=np.zeros(0),visits=np.zeros(0,dtype=np.uint16))
    q,identity,rng=cp.restore(raw,zero);expected=study.hashes(q);state=rng.getstate()
    cp.save(q,base,out,dict(nodes=q.nodes,splits=sorted(q.splits),binary_sha256=sha(Path(q.lib._name)),sources={str(Path(__file__)):sha(Path(__file__)),str(Path(study.__file__)):sha(Path(study.__file__))},basis_arrays_sha=study.hashes(base),original_full_identity_sha=sha(raw/'identity.json.zst'),basis='exact protected warm13 plus BOTH additions, before fresh updates',formal_pass=False),rng)
    del q;gc.collect();q,_,rr=cp.restore(out,base);assert study.hashes(q)==expected;assert rr.getstate()==state
    # Prove original COMPRESSED shard bytes are reconstructible, not just arrays.
    for record in meta['records']:
        data=getattr(q,record['field']).view(np.uint8)
        for part in record['parts']:
            i=part['offset'];size=min(4000000,len(data)-i)
            encoded=subprocess.check_output(['zstd','-q','-1','-c'],input=data[i:i+size].tobytes())
            assert hashlib.sha256(encoded).hexdigest()==part['sha256']
    os.link(raw/'identity.json.zst',out/'original-full-identity.json.zst')
    atomic(out/'original-full-receipt.json',json.load(open(raw/'receipt.json')))
    atomic(root/'compact-replay.json',dict(actual_compact_numeric_restore=True,all4_array_SHA_and_RNG_exact=True,original_compressed_shard_bytes_reencoded_SHA_exact=True,original_full_numeric_files='LOCAL preserved, not Git; exact original metadata plus compact numeric encoding in Git',raw_bytes=sum(p.stat().st_size for p in raw.iterdir()),compact_bytes=sum(p.stat().st_size for p in out.iterdir()),CPU=time.process_time()-begin,source_sha=sha(Path(__file__)),zstd_version=subprocess.check_output(['zstd','--version'],text=True).strip()))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);a=p.parse_args();run(a.seed)
