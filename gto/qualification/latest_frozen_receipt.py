"""Reconcile latest acceleration reports with pinned selected numeric parents.
Metadata is not file content. Identical frequency bytes alone cannot certify
policy identity. No credentials, network, download or training in this module.
"""
from pathlib import Path
import json
from gto.qualification.frozen_original_eval import verified_file,select_inputs

LATEST={
 17120101:dict(report=(848057343,187329,'30d7e356b8507acb4d08fda63bfcc9fec3ae7ebae9232dfa5d252d00f4821ef1'),
 source=(848057273,27463,'e2ccfebd28fd326e74044e4038b7eb9517f5e7353fa483aebbd8ecacbeae9d14'),
 frequency=(848057443,382357,'6b3853ff9437d3d71ee8b76abc295151f44a3be2196d1115927f77e076d53bbe')),
 17120102:dict(report=(848095413,185372,'5c68b502b8da8cb62b20cf4ba48b18b993be0cd09776da46ff7f800be78a74f5'),
 source=(848095318,27463,'e2ccfebd28fd326e74044e4038b7eb9517f5e7353fa483aebbd8ecacbeae9d14'),
 frequency=(848095461,351419,'0ef91c618d5b72f4b06c37fe023058d3ca1329cf29b3259b14b2576c3a136bc2')),
}
FIELDS=('R','A','prior','visits')

def reconcile(previous,latest,seed,creator_sha,frequency_digest):
    if (previous.get('seed')!=seed or latest.get('seed')!=seed
        or type(latest.get('adopted_updates')) is not int or latest['adopted_updates']!=0
        or latest.get('new_numeric_asset') is not None
        or latest.get('selected_numeric_asset') is not None):
        raise ValueError('latest report not an unchanged selected-policy receipt')
    if latest.get('source_sha')!=creator_sha:
        raise ValueError('latest report/source mismatch')
    digest=previous.get('digest')
    if not isinstance(digest,str) or len(digest)!=64 or latest.get('digest')!=digest or frequency_digest!=digest:
        raise ValueError('latest full-policy / frequency identity mismatch')
    if previous.get('mode') not in ('historical','current') or latest.get('mode')!=previous['mode']:
        raise ValueError('policy mode changed')
    if latest.get('policy_source_sha')!=previous.get('policy_source_sha',previous.get('source_sha')):
        raise ValueError('policy creator identity changed')
    for key in ('baseline_asset','baseline_SHA'):
        if previous.get(key) is None or latest.get(key)!=previous[key]:
            raise ValueError('fallback identity changed')
    arrays=previous.get('selected_array_SHA')
    if not isinstance(arrays,dict) or set(arrays)!=set(FIELDS) or any(not isinstance(v,str) or len(v)!=64 for v in arrays.values()):
        raise ValueError('selected array hashes absent')
    if not isinstance(previous.get('selected_rng'),list):
        raise ValueError('selected RNG absent')
    for key in ('selected_array_SHA','selected_rng'):
        if key in latest and latest[key]!=previous[key]:
            raise ValueError('latest selected optimizer witness changed')
    return dict(seed=seed,policy_digest=digest,unchanged_adoption_receipt=True,
                latest_report_matched=True,expected_arrays=arrays,expected_rng=previous['selected_rng'],
                actual_restore_verified=False,learning_updates=0,formal_pass=False)

def select_latest(folder,seed):
    selected,paths,previous=select_inputs(folder,seed)
    pin=LATEST[seed];rid,n,d=pin['report']
    latest=json.loads(verified_file(folder,str(rid)+'.json',n,d).read_text())
    sid,n,creator_sha=pin['source']
    verified_file(folder,str(sid)+'.py',n,creator_sha)
    fid,n,d=pin['frequency']
    freq=json.loads(verified_file(folder,str(fid)+'.json',n,d).read_text())
    receipt=reconcile(previous,latest,seed,creator_sha,freq.get('digest'))
    if receipt['policy_digest']!=selected['policy_digest']:
        raise ValueError('approved parent plan identity changed')
    return selected,paths,previous,receipt

def evaluate(folder,seed,**kwargs):
    # Existing restore function performs actual array/RNG and full-policy checks
    # before evaluation. No network transfer or branch approval bypass.
    from gto.qualification.frozen_original_eval import restore_and_evaluate
    _,_,_,receipt=select_latest(folder,seed)
    result=restore_and_evaluate(folder,seed,**kwargs)
    if result['selected_policy_digest']!=receipt['policy_digest'] or result['optimizer_unchanged'] is not True:
        raise ValueError('actual restore did not match latest unchanged receipt')
    receipt.pop('expected_arrays');receipt.pop('expected_rng')
    receipt['actual_restore_verified']=True
    return dict(latest=receipt,evaluation=result)
