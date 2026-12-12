import unittest
from gto.qualification import draft_storage_gate as gate

class DraftStorageGate(unittest.TestCase):
    def test_proxy_headerless_200_and_false_negative_network_are_not_anonymous(self):
        for record in ({'release_api_http':200,'public_control_http':200},
                       {'release_api_http':404,'public_control_http':200},
                       {'release_api_http':404,'public_control_http':403,'independently_unauthenticated':True}):
            with self.assertRaises(gate.Blocked):gate.anonymous(record,require_asset=False)
        verified=dict(release_api_http=404,public_control_http=200,independently_unauthenticated=True)
        gate.anonymous(verified,require_asset=False)
        with self.assertRaises(gate.Blocked):gate.probe(verified)
        verified.update(asset_api_http=404,asset_browser_http=404,authenticated_upload_http=201,
                        authenticated_download_http=200,readback_SHA_exact=True)
        gate.probe(verified)
        verified['asset_api_http']=200
        with self.assertRaises(gate.Blocked):gate.probe(verified)

    def test_exact_release_and_approved_byte_caps(self):
        target='2'*40;url='https://api.github.com/repos/kyoma1015/poker-sns/releases/1'
        meta=dict(id=1,tag_name=gate.TAG,target_commitish=target,draft=True,published_at=None,url=url,assets_url=url+'/assets')
        gate.release(meta,approved_id=1,target=target)
        for key,value in [('draft',False),('id',2),('published_at','today'),('target_commitish','main'),('url',url+'/other')]:
            with self.assertRaises(gate.Blocked):gate.release(dict(meta,**{key:value}),approved_id=1,target=target)
        self.assertEqual((gate.PER_SEED,gate.TOTAL),(805306368,1610612736))
        self.assertEqual(gate.budget(existing_by_seed={17120101:532001789,17120102:478798603},
            incoming_seed=17120101,incoming_bytes=273304579,common_bytes=148)[17120101],gate.PER_SEED)
        totals={17120101:0,17120102:0}
        totals=gate.budget(existing_by_seed=totals,incoming_seed=17120101,incoming_bytes=gate.PER_SEED)
        gate.budget(existing_by_seed=totals,incoming_seed=17120102,incoming_bytes=gate.PER_SEED)
        for incoming,common in ((gate.PER_SEED+1,0),(gate.PER_SEED,1)):
            with self.assertRaises(gate.Blocked):gate.budget(existing_by_seed=totals,incoming_seed=17120102,incoming_bytes=incoming,common_bytes=common)

    def test_upload_and_numeric_only_are_not_full_recovery(self):
        required=('readback_SHA_exact','all_arrays_exact','frozen_fallback_responses_exact','RNG_exact',
                  'nextstep_exact','source_build_exact','isolated_restore','parent_recompute_not_used','original_LOCAL_shards_not_used')
        ok=dict.fromkeys(required,True);gate.complete(ok)
        for key in required:
            with self.assertRaises(gate.Blocked):gate.complete(dict(ok,**{key:False}))

    def test_observer_never_bypasses_a_proxy(self):
        from unittest.mock import patch
        with patch.dict('os.environ',{'HTTPS_PROXY':'http://configured-policy-proxy'},clear=True):
            with self.assertRaisesRegex(gate.Blocked,'do not unset/bypass'):gate.observe({'release_id':470806129})

    def test_probe_writes_refuse_pull_request_or_other_repository(self):
        from unittest.mock import patch
        for values in ({}, {'GITHUB_REPOSITORY':gate.REPO,'GITHUB_EVENT_NAME':'pull_request'},
                       {'GITHUB_REPOSITORY':'other/repo','GITHUB_EVENT_NAME':'push','GITHUB_REF':'refs/heads/codex/c-native-hand169-bridge-20261023'}):
            with patch.dict('os.environ',values,clear=True):
                with self.assertRaisesRegex(gate.Blocked,'dedicated-branch push'):gate.harmless_probe({'release_id':470806129})

    def test_forwarded_metadata_is_exact_cap_checked_and_contains_no_token_fields(self):
        import json,copy
        from pathlib import Path
        target=json.loads(Path(gate.__file__).with_name('draft_storage_target.json').read_text())
        groups=[[copy.deepcopy(a)] for a in target['baselines']]
        self.assertEqual(len(gate.forwarded_records(groups,target)),2)
        for key,value in [('size',gate.PER_SEED+1),('digest','sha256:'+'0'*64),('name','unapproved'),('GH_TOKEN','forbidden-placeholder')]:
            broken=copy.deepcopy(groups);broken[0][0][key]=value
            with self.assertRaises(gate.Blocked):gate.forwarded_records(broken,target)
        with self.assertRaises(gate.Blocked):gate.forwarded_records([groups[0],[]],target)

    def test_completed_report_logging_accepts_its_own_seed(self):
        import contextlib,io,json
        from gto.qualification.snapshot_learning import emit_phase
        out=io.StringIO()
        with contextlib.redirect_stdout(out):emit_phase('independent_final',17120101,dict(seed=17120101,formal_pass=0,updates=14))
        record=json.loads(out.getvalue().split('=',1)[1]);self.assertEqual(record['seed'],17120101)
        self.assertEqual(record['phase'],'independent_final');self.assertEqual(record['updates'],14)

    def test_restore_legacy_fallback_label_preserves_order_and_checks_explicit_parent(self):
        from pathlib import Path
        from unittest.mock import patch
        from gto.qualification.snapshot_learning import restore_parents
        config=dict(baseline_asset=1,baseline_SHA='full',previous_delta_asset=3,previous_delta_SHA='last',
            restore_steps=[dict(directory='parent-0',id=2,SHA='first'),dict(directory='parent-1',id=3,SHA='last')])
        historical=dict(frozen_fallback_asset=1,frozen_fallback_SHA='full')
        current=dict(historical,numeric_parent_asset=2,numeric_parent_SHA='first')
        for metadata in (historical,current):
            with patch('gto.qualification.stream_numeric.restore',side_effect=[
                ('first-q',historical,'first-rng'),('last-q',metadata,'last-rng')]) as restore:
                self.assertEqual(restore_parents(Path('.'),config,'full-q'),('last-q','last-rng'))
                self.assertEqual(restore.call_args.args,(Path('parent-1'),'first-q'))
        with patch('gto.qualification.stream_numeric.restore',side_effect=[
            ('first-q',historical,'first-rng'),('last-q',dict(current,numeric_parent_asset=1),'last-rng')]):
            with self.assertRaisesRegex(ValueError,'numeric parent asset identity'):
                restore_parents(Path('.'),config,'full-q')

    def test_many_assets_share_neutral_context_but_each_denial_is_observed(self):
        import io,json,urllib.error
        from unittest.mock import patch
        urls=[]
        class Response(io.BytesIO):
            status=200
        class Opener:
            def open(self,request,timeout):
                url=request.full_url;urls.append(url)
                self_headers={k.lower():v for k,v in request.header_items()}
                assert 'authorization' not in self_headers and 'cookie' not in self_headers
                if url.endswith('/rate_limit'):return Response(json.dumps({'resources':{'core':{'limit':60,'remaining':60}}}).encode())
                if url.endswith('/poker-sns'):return Response(b'{}')
                raise urllib.error.HTTPError(url,404,'missing',{},io.BytesIO(b''))
        targets=[dict(release_id=470806129,asset_id=i,browser_url=f'https://github.com/{gate.REPO}/releases/download/draft/{i}') for i in range(1,29)]
        with patch.dict('os.environ',{},clear=True),patch('urllib.request.build_opener',return_value=Opener()):
            proofs=list(gate.observe_many(targets))
        self.assertEqual(len(proofs),28)
        for proof in proofs:gate.anonymous(proof,require_asset=True)
        self.assertEqual(sum('/releases/assets/' in u for u in urls),28)
        self.assertEqual(sum('/releases/download/' in u for u in urls),28)
        self.assertEqual(sum(u.endswith('/rate_limit') for u in urls),1)
        self.assertEqual(sum('api.github.com' in u for u in urls),31)

    def test_many_assets_rate_limit_is_never_denied_access_evidence(self):
        import io,json,urllib.error
        from unittest.mock import patch
        class Response(io.BytesIO):status=200
        class Opener:
            def open(self,request,timeout):
                u=request.full_url
                if u.endswith('/rate_limit'):return Response(json.dumps({'resources':{'core':{'limit':60,'remaining':60}}}).encode())
                if u.endswith('/poker-sns'):return Response(b'{}')
                if '/assets/' in u:raise urllib.error.HTTPError(u,403,'rate limit',{'X-RateLimit-Remaining':'0','Retry-After':'60'},io.BytesIO(b'rate limit'))
                raise urllib.error.HTTPError(u,404,'missing',{},io.BytesIO(b''))
        target=dict(release_id=470806129,asset_id=1,browser_url=f'https://github.com/{gate.REPO}/releases/download/draft/1')
        with patch.dict('os.environ',{},clear=True),patch('urllib.request.build_opener',return_value=Opener()):
            with self.assertRaisesRegex(gate.Blocked,'rate limit'):list(gate.observe_many([target]))

    def test_ambiguous_403_is_never_privacy_evidence(self):
        evidence=dict(release_api_http=404,public_control_http=200,
                      independently_unauthenticated=True,asset_api_http=404,
                      asset_browser_http=404)
        for key in ('release_api_http','asset_api_http','asset_browser_http'):
            with self.assertRaises(gate.Blocked):
                gate.anonymous(dict(evidence,**{key:403}),require_asset=True)

    def test_insufficient_budget_stops_before_asset_requests(self):
        import io,json
        from unittest.mock import patch
        class Response(io.BytesIO):status=200
        class Opener:
            def open(self,request,timeout):
                if not request.full_url.endswith('/rate_limit'):
                    raise AssertionError('request before budget preflight')
                return Response(json.dumps({'resources':{'core':{'limit':60,'remaining':5}}}).encode())
        target=dict(release_id=470806129,asset_id=1,browser_url=f'https://github.com/{gate.REPO}/releases/download/draft/1')
        with patch.dict('os.environ',{},clear=True),patch('urllib.request.build_opener',return_value=Opener()):
            with self.assertRaisesRegex(gate.Blocked,'insufficient anonymous budget'):
                list(gate.observe_many([target]))


class SplitTests(unittest.TestCase):
    def setUp(self):
        import hashlib,json
        self.target={'release_id':470806129,'baselines':[]}
        self.proof=dict(independently_unauthenticated=True,public_control_http=200,release_api_http=404,asset_api_http=404,asset_browser_http=404,core_rate_limit=60,request_authorization=False,cookie_jar=False)
        raw=json.dumps({'kind':'non-sensitive access-control probe; NOT a strategy','repo':gate.REPO,'approved_release':gate.TAG},sort_keys=True).encode()+b'\n'
        self.probe=dict(self.proof,authenticated_download_http=200,authenticated_upload_http=None,existing_probe_reused=True,readback_SHA_exact=True,probe_bytes=len(raw),probe_sha256=hashlib.sha256(raw).hexdigest(),probe_asset_id=999,browser_url=f'https://github.com/{gate.REPO}/releases/download/draft/probe')

    def build(self,n):
        from unittest.mock import patch
        groups=[[dict(id=i+1+j*100,name=f'seed-{s}-{i}',size=1,digest='sha256:'+'a'*64,browser_download_url=f'https://github.com/{gate.REPO}/releases/download/draft/{s}-{i}') for i in range(n)] for j,s in enumerate(gate.SEEDS)]
        shards=gate.verification_shards(groups,self.target,self.probe)
        with patch.object(gate,'observe_many',side_effect=lambda targets: iter([dict(self.proof) for t in targets])) as observe:
            receipts=[gate.verify_shard(shards,i,self.target) for i in range(gate.SHARDS)]
            self.assertEqual(observe.call_count,sum(bool(s) for s in shards))
        return shards,receipts,[a for s in shards for a in s]

    def test_all_assets_and_caps(self):
        for n in (1,18,47):
            s,r,a=self.build(n)
            self.assertLessEqual(max(map(len,s)),24)
            self.assertEqual(len(gate.aggregate_shards(s,r,self.target,a)),2*n+1)
        with self.assertRaises(gate.Blocked):self.build(48)

    def test_fail_closed(self):
        import copy
        s,r,a=self.build(18)
        for mutation in ('missing','duplicate','wrong_asset','wrong_release','403','credential','inventory_missing','inventory_extra','missing_shard','reordered'):
            x,y=copy.deepcopy(r),copy.deepcopy(a)
            if mutation=='missing':x[0].pop()
            elif mutation=='duplicate':x[0][1]=x[0][0]
            elif mutation=='wrong_asset':x[0][0]['asset']['digest']='sha256:'+'b'*64
            elif mutation=='wrong_release':x[0][0]['release_id']=0
            elif mutation=='403':x[0][0]['evidence']['asset_browser_http']=403
            elif mutation=='credential':x[0][0]['evidence']['request_authorization']=True
            elif mutation=='inventory_missing':y.pop()
            elif mutation=='inventory_extra':y.append(y[0])
            elif mutation=='missing_shard':x.pop()
            elif mutation=='reordered':x[0].reverse()
            with self.subTest(mutation=mutation),self.assertRaises(gate.Blocked):gate.aggregate_shards(s,x,self.target,y)

    def test_short_observer(self):
        from unittest.mock import patch
        s,_,_=self.build(1)
        with patch.object(gate,'observe_many',return_value=iter([])):
            with self.assertRaises(gate.Blocked):gate.verify_shard(s,0,self.target)

    def test_bad_probe(self):
        for k,v in [('readback_SHA_exact',False),('probe_sha256','bad'),('asset_api_http',200),('probe_bytes',1)]:
            with self.subTest(k=k),self.assertRaises(gate.Blocked):gate.probe_record(dict(self.probe,**{k:v}))
