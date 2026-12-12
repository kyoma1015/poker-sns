"""Fail-closed preflight for a FUTURE approved 9max continuation.

No optimizer calls, writer, uploader, workflow trigger, or approval creation.
The existing release budgets belong to HU seeds; 9max must never implicitly
reuse these namespaces. A future separate owner-approved implementation must
bind an allocation, source, archived state, and independent approval receipt.
"""
import hashlib,json,re
from gto.qualification.compact_native_replay import ARCHIVES
from gto.qualification.draft_storage_gate import SEEDS,PER_SEED,TOTAL,Blocked

# No approved receipt or allocation exists for this branch. Hard fail closed.
OWNER_APPROVAL_SHA256=None
SOURCE_BRANCH='refs/heads/fix/gto-pr120-privacy-isolated-20261211'
PLAN_FIELDS={'schema','repo','ref','head','seed','mode','archive_blob_sha',
             'max_updates','max_infosets','row_budget_bytes','wall_seconds',
             'storage_bucket','max_output_bytes','inventory_sha256'}

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def sha(value):return hashlib.sha256(canonical(value)).hexdigest()

def inventory_budget(assets, planned):
    """Compute one reservation for ALL outputs against the SAME inventory.

    Only recognized existing HU namespaces and the fixed harmless probe may
    appear. No implicit new seed, pruning, replacement, or upload is allowed.
    This is planning, not a concurrency-safe reservation or publication grant.
    """
    totals={s:0 for s in SEEDS};common=0;seen=set();names=set()
    for a in assets:
        if (type(a.get('id')) is not int or a['id']<=0 or type(a.get('size')) is not int or a['size']<=0
            or not isinstance(a.get('name'),str) or not re.fullmatch(r'sha256:[0-9a-f]{64}',a.get('digest') or '')
            or a['id'] in seen or a['name'] in names):
            raise Blocked('unique authenticated asset identity required')
        seen.add(a['id']);names.add(a['name'])
        owners=[s for s in SEEDS if a['name'].startswith(f'seed-{s}-')]
        if len(owners)==1:totals[owners[0]]+=a['size']
        elif a['name']=='access-probe-20261206.json' and a['size']==148:common+=148
        else:raise Blocked('unallocated storage namespace')
    if not isinstance(planned,dict) or not set(planned)<=set(SEEDS) or any(type(v) is not int or v<0 for v in planned.values()):
        raise Blocked('explicit existing allocation required')
    after={s:totals[s]+planned.get(s,0) for s in SEEDS}
    if max(after.values())>PER_SEED or sum(after.values())+common>TOTAL:
        raise Blocked('owner 768MiB each / 1.5GiB total cap')
    return dict(existing_by_seed=totals,projected_by_seed=after,common_bytes=common,
                projected_total=sum(after.values())+common,remaining_total=TOTAL-sum(after.values())-common,
                publication_authorized=False)

def _check_plan(plan,*,actual_head,receipt,assets,approved_digest):
    if (not isinstance(approved_digest,str) or not re.fullmatch(r'[0-9a-f]{64}',approved_digest)
        or not isinstance(receipt,dict) or sha(receipt)!=approved_digest
        or set(receipt)!={'plan','owner_approved','allocation_explicit'}
        or receipt['owner_approved'] is not True or receipt['allocation_explicit'] is not True
        or receipt['plan']!=plan):
        raise Blocked('independently pinned owner approval and allocation required')
    if set(plan)!=PLAN_FIELDS or plan['schema']!='nine-resume-plan-v1' or plan['repo']!='kyoma1015/poker-sns' or plan['ref']!=SOURCE_BRANCH:
        raise Blocked('exact isolated execution scope required')
    if not re.fullmatch(r'[0-9a-f]{40}',actual_head or '') or plan['head']!=actual_head:
        raise Blocked('approved immutable HEAD required')
    pair=(plan['seed'],plan['mode'])
    if pair not in ARCHIVES or plan['archive_blob_sha']!=ARCHIVES[pair][1]:
        raise Blocked('pinned 9max source checkpoint required')
    limits={'max_updates':(1,1000),'max_infosets':(20001,100000),'row_budget_bytes':(1,256*1024**2),
            'wall_seconds':(1,600),'max_output_bytes':(1,PER_SEED)}
    for k,(lo,hi) in limits.items():
        if type(plan[k]) is not int or not lo<=plan[k]<=hi:raise Blocked('bounded '+k+' required')
    if plan['storage_bucket'] not in SEEDS:raise Blocked('explicit approved existing storage allocation required')
    if sha(sorted(assets,key=lambda a:a['id']))!=plan['inventory_sha256']:
        raise Blocked('approved inventory changed; no stale budget')
    budget=inventory_budget(assets,{plan['storage_bucket']:plan['max_output_bytes']})
    return dict(plan_sha256=sha(plan),budget=budget,preflight_valid=True,
                optimizer_execution_authorized=False,publication_authorized=False,formal_pass=False)

def preflight(plan,*,actual_head,receipt,assets):
    # Caller cannot supply an approval digest. No way to self-approve with env,
    # command-line flags, or an otherwise well-formed request.
    return _check_plan(plan,actual_head=actual_head,receipt=receipt,assets=assets,approved_digest=OWNER_APPROVAL_SHA256)
