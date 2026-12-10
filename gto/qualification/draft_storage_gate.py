"""Fail closed before owner-approved Draft checkpoint transfer.

No credentials, networking or mutation are implemented here. In particular,
removing client Authorization/Cookie headers does not prove a managed proxy's
request is anonymous. A status without verified request context is insufficient.
"""
REPO='kyoma1015/poker-sns'
TAG='gto-pr120-checkpoints-20261205'
SEEDS=(17120101,17120102)
PER_SEED=768*1024**2
TOTAL=1536*1024**2

class Blocked(ValueError):pass

def release(metadata,*,approved_id,target):
    if (metadata.get('id')!=approved_id or metadata.get('tag_name')!=TAG
        or metadata.get('target_commitish')!=target or metadata.get('draft') is not True
        or metadata.get('published_at') is not None):
        raise Blocked('exact new Draft release identity/state required; never modify an existing or published release')
    prefix=f'https://api.github.com/repos/{REPO}/releases/{approved_id}'
    if metadata.get('url')!=prefix or metadata.get('assets_url')!=prefix+'/assets':
        raise Blocked('approved repository/release only')

def anonymous(evidence,*,require_asset):
    if evidence.get('independently_unauthenticated') is not True:
        raise Blocked('headerless client is not independent anonymous evidence; proxy may inject credentials')
    if evidence.get('public_control_http')!=200:
        raise Blocked('anonymous positive network control must succeed')
    required=['release_api_http']+(['asset_api_http','asset_browser_http'] if require_asset else [])
    if any(evidence.get(k) not in (401,404) for k in required):
        raise Blocked('unauthorized metadata/asset disclosure or missing denied-access evidence')

def probe(evidence):
    # Checkpoint bytes must not precede the actual probe's authenticated roundtrip
    # and denied third-party retrieval. An empty Draft alone is not this proof.
    anonymous(evidence,require_asset=True)
    if (evidence.get('authenticated_upload_http')!=201
        or evidence.get('authenticated_download_http')!=200
        or evidence.get('readback_SHA_exact') is not True):
        raise Blocked('actual harmless probe upload/download/SHA required before checkpoint transfer')

def budget(*,existing_by_seed,incoming_seed,incoming_bytes,common_bytes=0):
    if (set(existing_by_seed)!=set(SEEDS) or incoming_seed not in SEEDS
        or type(incoming_bytes) is not int or incoming_bytes<=0
        or type(common_bytes) is not int or common_bytes<0
        or any(type(v) is not int or v<0 for v in existing_by_seed.values())):
        raise Blocked('finite explicit seed/common byte accounting required')
    totals=dict(existing_by_seed);totals[incoming_seed]+=incoming_bytes
    if max(totals.values())>PER_SEED or sum(totals.values())+common_bytes>TOTAL:
        raise Blocked('owner-approved 768MiB per seed / 1.5GiB total limit')
    return totals

def complete(receipt):
    required=('readback_SHA_exact','all_arrays_exact','frozen_fallback_responses_exact',
              'RNG_exact','nextstep_exact','source_build_exact','isolated_restore',
              'parent_recompute_not_used','original_LOCAL_shards_not_used')
    if any(receipt.get(k) is not True for k in required):
        raise Blocked('upload success or numeric-only reconstruction is not complete independent recovery')

def observe_many(targets,*,wait_budget_seconds=0):
    """Read-only neutral runner evidence; refuse credential-injecting proxies.

    Intended for the existing GitHub-hosted qualification job, not Cloud. urllib
    has no cookie jar, netrc, Git credential helper or Authorization header here.
    A successful public control and anonymous core limit60 are both required.
    """
    import os,json,urllib.request,urllib.error,time
    if type(wait_budget_seconds) is not int or not 0<=wait_budget_seconds<=3700:
        raise Blocked('bounded anonymous reset wait required')
    deadline=time.monotonic()+wait_budget_seconds
    def pause(seconds):
        if not 1<=seconds<=3700 or seconds>deadline-time.monotonic():
            raise Blocked('anonymous rate budget did not recover within approved wait')
        print('ANONYMOUS_RATE_WAIT_SECONDS='+str(int(seconds)),flush=True)
        time.sleep(seconds)
    proxies=[k for k in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','http_proxy','https_proxy','all_proxy') if os.environ.get(k)]
    if proxies:raise Blocked('independent observation refuses a configured proxy; do not unset/bypass it')
    targets=list(targets)
    if not targets:raise Blocked('explicit observation targets required')
    rid=470806129
    if any(type(t.get('release_id')) is not int or t['release_id']!=rid for t in targets):raise Blocked('approved release ID')
    opener=urllib.request.build_opener()
    def get(url):
        for attempt in range(3):
            request=urllib.request.Request(url,headers={'User-Agent':'Poker-ID-PR120-anonymous-access-proof','Accept':'application/vnd.github+json'})
            try:
                with opener.open(request,timeout=20) as response:return response.status,response.read(1048576)
            except urllib.error.HTTPError as error:
                body=error.read(1048576)
                limited=error.code in (403,429) and (error.headers.get('Retry-After') or error.headers.get('X-RateLimit-Remaining')=='0' or b'rate limit' in body.lower())
                if limited:
                    wait=float(error.headers.get('Retry-After') or max(2,float(error.headers.get('X-RateLimit-Reset') or time.time()+2)-time.time()+1))
                    if attempt==2:raise Blocked('anonymous rate limit; no access proof')
                    if wait_budget_seconds:
                        pause(wait)
                    else:
                        if wait>30:raise Blocked('anonymous rate limit; no access proof, stop rather than treat403 as privacy')
                        time.sleep(wait)
                    continue
                return error.code,b''
    root=f'https://api.github.com/repos/{REPO}'
    needed=4+2*sum(bool(t.get('asset_id')) for t in targets)
    if needed>60:raise Blocked('anonymous batch exceeds full core budget')
    # Wait only before asset checks, using the provider's actual reset time.
    # Preserve the old fail-closed behavior unless this caller opts in.
    for attempt in range(3):
        rate_status,rate=get('https://api.github.com/rate_limit')
        core=json.loads(rate).get('resources',{}).get('core',{}) if rate_status==200 else {}
        limit=core.get('limit');remaining=core.get('remaining')
        if type(remaining) is not int or limit!=60 or not 0<=remaining<=limit:
            raise Blocked('unverified anonymous rate budget')
        if remaining>=needed:break
        if not wait_budget_seconds or attempt==2:
            raise Blocked('insufficient anonymous budget; no access proof')
        reset=core.get('reset')
        if type(reset) is not int or reset<=0:
            raise Blocked('unverified anonymous reset time')
        pause(max(2,reset-time.time()+2))
    else:raise Blocked('anonymous budget unavailable')
    control,_=get(root)
    status,_=get(root+f'/releases/{rid}')
    evidence=dict(public_control_http=control,release_api_http=status,core_rate_limit=limit,
        independently_unauthenticated=(limit==60 and not proxies),request_authorization=False,cookie_jar=False,
        context='GitHub-hosted direct HTTPS; no proxy or request credential, anonymous rate-limit control')
    # One neutral request context for this bounded job, not one fresh rate/
    # release/control probe per asset. Still query EVERY asset/API and browser.
    anonymous(evidence,require_asset=False)
    for target in targets:
        proof=dict(evidence)
        if target.get('asset_id'):
            aid=target['asset_id'];browser=target['browser_url']
            if type(aid) is not int or not browser.startswith(f'https://github.com/{REPO}/releases/download/'):
                raise Blocked('approved asset endpoint')
            proof['asset_api_http']=get(root+f'/releases/assets/{aid}')[0]
            proof['asset_browser_http']=get(browser)[0]
        yield proof

def observe(target):
    return next(observe_many([target]))

def forwarded_records(groups,target):
    """Only non-sensitive approved-asset metadata crosses workflow outputs."""
    records=[];seen=set()
    for seed,items in zip(SEEDS,groups):
        if not items:raise Blocked('both writer output groups required')
        total=0
        for a in items:
            if set(a)!=set(('id','name','size','digest','browser_download_url')):raise Blocked('metadata fields only')
            if type(a['id']) is not int or a['id'] in seen or not a['name'].startswith(f'seed-{seed}-') or type(a['size']) is not int or a['size']<=0:raise Blocked('asset identity')
            if not a['digest'].startswith('sha256:') or len(a['digest'])!=71:raise Blocked('asset SHA')
            if not a['browser_download_url'].startswith(f'https://github.com/{REPO}/releases/download/'):raise Blocked('approved asset URL')
            seen.add(a['id']);total+=a['size'];records.append(a)
        if total>PER_SEED:raise Blocked('owner per-seed cap')
    if sum(a['size'] for a in records)+148>TOTAL:raise Blocked('owner total cap')
    for expected in target['baselines']:
        actual=next((a for a in records if a['id']==expected['id']),None)
        if actual is None or any(actual[k]!=expected[k] for k in ('id','name','size','digest')):
            raise Blocked('immutable real baseline metadata changed')
    return records


def harmless_probe(target):
    """Official same-repo ephemeral Actions credential; no Cloud credential export.

    Only a fixed public-constant probe is written to the approved new Draft.
    This function never uploads a checkpoint, changes a release, or prints a
    token/redirect. Existing matching probe bytes are reused, never overwritten.
    """
    import json,subprocess,tempfile,hashlib,os
    from pathlib import Path
    if os.environ.get('GITHUB_REPOSITORY')!=REPO or os.environ.get('GITHUB_EVENT_NAME')!='push' or os.environ.get('GITHUB_REF')!='refs/heads/codex/c-native-hand169-bridge-20261023':
        raise Blocked('probe writes only from approved same-repo dedicated-branch push')
    evidence=observe(target);anonymous(evidence,require_asset=False)
    rid=target['release_id'];endpoint=f'repos/{REPO}/releases/{rid}'
    meta=json.loads(subprocess.check_output(['gh','api',endpoint],text=True))
    release(meta,approved_id=rid,target='262f0ee5a16c292c8efd1dbd02ac2f2efc544ddf')
    # No new account permission, credential copy, artifact/cache or paid runner.
    name='access-probe-20261206.json'
    raw=json.dumps({'kind':'non-sensitive access-control probe; NOT a strategy','repo':REPO,'approved_release':TAG},sort_keys=True).encode()+b'\n'
    expected=hashlib.sha256(raw).hexdigest();existing=[a for a in meta['assets'] if a['name']==name]
    if len(existing)>1 or sum(a['size'] for a in meta['assets'])+len(raw)>TOTAL:raise Blocked('probe identity/owner total cap')
    if existing:
        asset=existing[0];upload_status=None
        if asset.get('digest')!='sha256:'+expected or asset['size']!=len(raw):raise Blocked('existing probe mismatch; no overwrite')
    else:
        with tempfile.TemporaryDirectory(prefix='approved-probe-') as tmp:
            path=Path(tmp)/name;path.write_bytes(raw)
            response=subprocess.check_output(['gh','api','--include','--method','POST',f'https://uploads.github.com/repos/{REPO}/releases/{rid}/assets?name={name}',
                '--header','Content-Type: application/octet-stream','--input',str(path)],text=True)
        headers,body=response.split('\n\n',1);upload_status=int(headers.splitlines()[0].split()[1]);asset=json.loads(body)
        if upload_status!=201 or asset.get('digest')!='sha256:'+expected or asset['size']!=len(raw):raise Blocked('probe upload/SHA')
    # Capture response in memory; never log headers or a signed redirect URL.
    response=subprocess.check_output(['gh','api','--include',asset['url'],'--header','Accept: application/octet-stream'])
    headers,readback=response.replace(b'\r\n',b'\n').split(b'\n\n',1)
    download_status=int(headers.splitlines()[0].split()[1])
    if download_status!=200 or readback!=raw:raise Blocked('actual probe readback bytes mismatch')
    evidence=observe(dict(target,asset_id=asset['id'],browser_url=asset['browser_download_url']))
    evidence.update(authenticated_upload_http=upload_status,authenticated_download_http=download_status,
        readback_SHA_exact=(hashlib.sha256(readback).hexdigest()==expected),probe_asset_id=asset['id'],
        probe_bytes=len(raw),probe_sha256=expected,browser_url=asset['browser_download_url'],
        checkpoint_bytes_uploaded=0,existing_probe_reused=bool(existing))
    if target.get('baselines'):
        checks=[]
        for expected in target['baselines']:
            actual=next((a for a in meta['assets'] if a['id']==expected['id']),None)
            if actual is None or any(actual[k]!=expected[k] for k in ('id','name','size','digest')):raise Blocked('immutable actual baseline metadata')
            proof=observe(dict(target,asset_id=actual['id'],browser_url=actual['browser_download_url']));anonymous(proof,require_asset=True)
            checks.append(dict(asset_id=actual['id'],SHA=actual['digest'],evidence=proof))
        evidence['baseline_assets_anonymous_verified']=True;evidence['baseline_proofs']=checks
    # Reuse is not a claim this execution performed an upload.
    if not existing:probe(evidence)
    else:
        anonymous(evidence,require_asset=True)
        if download_status!=200 or evidence['readback_SHA_exact'] is not True:raise Blocked('reused probe roundtrip')
    return evidence

SHARDS=4
MAX_SHARD_ASSETS=24
ASSET_FIELDS=('id','name','size','digest','browser_download_url')


def probe_record(evidence):
    import hashlib,json
    anonymous(evidence,require_asset=True)
    raw=json.dumps({'kind':'non-sensitive access-control probe; NOT a strategy','repo':REPO,'approved_release':TAG},sort_keys=True).encode()+b'\n'
    expected=hashlib.sha256(raw).hexdigest()
    if (evidence.get('authenticated_download_http')!=200 or evidence.get('readback_SHA_exact') is not True
        or (evidence.get('authenticated_upload_http')!=201 and evidence.get('existing_probe_reused') is not True)
        or evidence.get('probe_bytes')!=len(raw) or evidence.get('probe_sha256')!=expected
        or type(evidence.get('probe_asset_id')) is not int or evidence['probe_asset_id']<=0):
        raise Blocked('exact harmless probe receipt required')
    return dict(id=evidence['probe_asset_id'],name='access-probe-20261206.json',size=len(raw),
                digest='sha256:'+expected,browser_download_url=evidence['browser_url'])


def verification_shards(groups,target,probe_evidence):
    records=forwarded_records(groups,target)+[probe_record(probe_evidence)]
    if len({a['id'] for a in records})!=len(records) or len({a['name'] for a in records})!=len(records):
        raise Blocked('duplicate asset identity')
    records.sort(key=lambda a:a['id'])
    shards=[records[i::SHARDS] for i in range(SHARDS)]
    if any(len(s)>MAX_SHARD_ASSETS for s in shards):
        raise Blocked('asset inventory exceeds bounded verification capacity')
    return shards


def verify_shard(shards,index,target):
    if type(index) is not int or not 0<=index<SHARDS:
        raise Blocked('invalid verification shard')
    records=shards[index]
    if not records:return []
    targets=[dict(target,asset_id=a['id'],browser_url=a['browser_download_url']) for a in records]
    proofs=list(observe_many(targets))
    if len(proofs)!=len(records):raise Blocked('incomplete anonymous observations')
    return [dict(asset=a,release_id=target['release_id'],evidence=p) for a,p in zip(records,proofs)]


def aggregate_shards(shards,receipts,target,inventory):
    if len(shards)!=SHARDS or len(receipts)!=SHARDS:raise Blocked('all verification shards required')
    expected=[a for s in shards for a in s]
    if len({a['id'] for a in expected})!=len(expected):raise Blocked('duplicate expected asset')
    actual=[]
    for a in inventory:
        if not all(k in a for k in ASSET_FIELDS):raise Blocked('incomplete release inventory')
        actual.append({k:a[k] for k in ASSET_FIELDS})
    if sorted(actual,key=lambda a:a['id'])!=sorted(expected,key=lambda a:a['id']):
        raise Blocked('release inventory does not match all forwarded assets')
    combined=[]
    for records,proofs in zip(shards,receipts):
        if not isinstance(proofs,list) or len(proofs)!=len(records):raise Blocked('missing or extra shard receipts')
        for asset,proof in zip(records,proofs):
            if (not isinstance(proof,dict) or set(proof)!= {'asset','release_id','evidence'}
                or proof['asset']!=asset or proof['release_id']!=target['release_id']):
                raise Blocked('receipt asset or release identity mismatch')
            evidence=proof['evidence']
            if (evidence.get('core_rate_limit')!=60 or evidence.get('request_authorization') is not False
                or evidence.get('cookie_jar') is not False):raise Blocked('neutral request context required')
            anonymous(evidence,require_asset=True)
            combined.append(proof)
    return sorted(combined,key=lambda p:p['asset']['id'])


def read_release_inventory(target):
    # Authenticated read-only inventory is separate from the neutral observers.
    import json,subprocess
    rid=target['release_id'];endpoint=f'repos/{REPO}/releases/{rid}'
    meta=json.loads(subprocess.check_output(['gh','api',endpoint],text=True))
    release(meta,approved_id=rid,target='262f0ee5a16c292c8efd1dbd02ac2f2efc544ddf')
    pages=json.loads(subprocess.check_output(['gh','api','--paginate','--slurp',endpoint+'/assets?per_page=100'],text=True))
    return [a for page in pages for a in page]


if __name__=='__main__':
    import json,sys,os
    from pathlib import Path
    target=json.loads(Path(__file__).with_name('draft_storage_target.json').read_text())
    if '--aggregate-forwarded-assets' in sys.argv or ('--verify-forwarded-assets' in sys.argv and 'PRIVACY_SHARD' in os.environ):
        import os
        groups=[json.loads(os.environ[f'APPROVED_ASSETS_{seed}']) for seed in SEEDS]
        shards=verification_shards(groups,target,json.loads(os.environ['TRUSTED_PROBE_EVIDENCE']))
        if '--verify-forwarded-assets' in sys.argv:
            index=int(os.environ['PRIVACY_SHARD'])
            receipts=verify_shard(shards,index,target)
            for proof in receipts:anonymous(proof['evidence'],require_asset=True)
            with open(os.environ['GITHUB_OUTPUT'],'a') as output:
                output.write('receipts='+json.dumps(receipts,separators=(',',':'))+'\n')
        else:
            receipts=[json.loads(os.environ[f'PRIVACY_RECEIPTS_{i}']) for i in range(SHARDS)]
            combined=aggregate_shards(shards,receipts,target,read_release_inventory(target))
            for proof in combined:
                asset=proof['asset']
                print('ACTUAL_SNAPSHOT_ANONYMOUS_DENIAL='+json.dumps(dict(asset_id=asset['id'],bytes=asset['size'],SHA=asset['digest'],evidence=proof['evidence']),sort_keys=True),flush=True)
            print('ALL_DRAFT_ASSETS_ANONYMOUS_DENIAL='+json.dumps(dict(count=len(combined),bytes=sum(p['asset']['size'] for p in combined),release_id=target['release_id']),sort_keys=True),flush=True)
        sys.exit(0)
    if '--verify-forwarded-assets' in sys.argv:
        import os
        records=forwarded_records([json.loads(os.environ[f'APPROVED_ASSETS_{seed}']) for seed in SEEDS],target)
        targets=[dict(target,asset_id=a['id'],browser_url=a['browser_download_url']) for a in records]
        for asset,evidence in zip(records,observe_many(targets)):
            anonymous(evidence,require_asset=True)
            print('ACTUAL_SNAPSHOT_ANONYMOUS_DENIAL='+json.dumps(dict(asset_id=asset['id'],bytes=asset['size'],SHA=asset['digest'],evidence=evidence),sort_keys=True),flush=True)
        sys.exit(0)
    if '--probe' in sys.argv:
        result=harmless_probe(target)
        print('DRAFT_STORAGE_PROBE_EVIDENCE='+json.dumps(result,sort_keys=True),flush=True)
        import os
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'],'a') as output:output.write('evidence='+json.dumps(result,separators=(',',':'))+'\n')
    else:
        result=observe(target)
        print('INDEPENDENT_DRAFT_ACCESS_EVIDENCE='+json.dumps(result,sort_keys=True),flush=True)
        anonymous(result,require_asset=bool(target.get('asset_id')))
