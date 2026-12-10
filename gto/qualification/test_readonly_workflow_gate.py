"""New tests for the separate read-only workflow; no live asset requests."""
import copy,json,os,unittest
from unittest.mock import patch
from gto.qualification import readonly_privacy_audit as p,approved_readonly_eval as a
from gto.qualification import frozen_original_eval as f
from gto.qualification.draft_storage_gate import Blocked

def fixture():
    pin,target,shards=p.pinned()
    proof=dict(independently_unauthenticated=True,public_control_http=200,release_api_http=404,
        asset_api_http=404,asset_browser_http=404,core_rate_limit=60,request_authorization=False,cookie_jar=False)
    receipts=[[dict(asset=copy.deepcopy(asset),release_id=pin['release_id'],evidence=dict(proof)) for asset in shard] for shard in shards]
    base='https://api.github.com/repos/kyoma1015/poker-sns/releases/'
    meta=dict(id=pin['release_id'],tag_name=pin['tag'],target_commitish=pin['target'],draft=True,published_at=None,
              url=base+str(pin['release_id']),assets_url=base+str(pin['release_id'])+'/assets',
              assets=[dict(asset,url=base+'assets/'+str(asset['id'])) for asset in pin['assets']])
    env={f'READONLY_PRIVACY_RECEIPTS_{i}':json.dumps(r) for i,r in enumerate(receipts)}
    return pin,receipts,meta,env

class ReadOnlyWorkflow(unittest.TestCase):
    def test_exact_live_inventory_and_existing_input_plan(self):
        pin,receipts,meta,env=fixture()
        self.assertEqual(len(p.combined(receipts,meta['assets'])),36)
        self.assertEqual(sum(r['size'] for r in pin['assets']),1181078829)
        for seed in a.gate.SEEDS:
            rows=a.inventory_guard(meta,env,seed)
            self.assertEqual(len(rows),9 if seed==17120101 else 8)
            self.assertTrue(all(x['id']==y['id'] for x,y in rows))
    def test_live_inventory_changes_and_missing_receipts_refused(self):
        _,receipts,meta,env=fixture()
        for change in ('missing','size','digest','draft','extra'):
            m=copy.deepcopy(meta)
            if change=='missing':m['assets'].pop()
            elif change=='extra':m['assets'].append(dict(m['assets'][0],id=999999999))
            elif change=='draft':m['draft']=False
            elif change=='size':m['assets'][0]['size']+=1
            else:m['assets'][0]['digest']='sha256:'+'f'*64
            with self.subTest(change=change),self.assertRaises(Blocked):
                a.inventory_guard(m,env,17120101)
        broken=copy.deepcopy(receipts);broken[0].pop()
        with self.assertRaises(Blocked):p.combined(broken)
    def test_anonymous_403_or_credential_is_never_pass(self):
        _,receipts,_,_=fixture()
        for key,value in (('asset_api_http',403),('asset_browser_http',200),('request_authorization',True),
                          ('cookie_jar',True),('core_rate_limit',5000),('independently_unauthenticated',False)):
            r=copy.deepcopy(receipts);r[0][0]['evidence'][key]=value
            with self.subTest(key=key),self.assertRaises(Blocked):p.combined(r)
        with patch.dict(os.environ,{'GH_TOKEN':'test-not-a-credential'}),patch.object(p.gate,'verify_shard') as observer:
            with self.assertRaises(Blocked):p.verify(0)
            observer.assert_not_called()
    def test_learning_and_read_approval_are_mutually_exclusive(self):
        e=dict(GITHUB_REPOSITORY=a.gate.REPO,GITHUB_EVENT_NAME='push',
               GITHUB_REF='refs/heads/codex/c-native-hand169-bridge-20261023',
               GITHUB_SHA='a'*40,GTO_PR120_APPROVED_READ_SHA='a'*40,GH_TOKEN='test-only')
        a.authorize(e)
        with self.assertRaises(Blocked):a.authorize(dict(e,GTO_PR120_APPROVED_LEARNING_SHA='a'*40))
    def test_single_restore_three_context_budget(self):
        contexts=f.evaluation_contexts('all')
        self.assertEqual(contexts,{'rfi':(), 'vs_open3p5':(9,), 'vs_3bet10p5':(8,23)})
        labels=['AA','AQs','72o'];n=2**25
        f.jam_budget(contexts,labels,n,9*n)
        with self.assertRaisesRegex(ValueError,'budget'):f.jam_budget(contexts,labels,n,9*n-1)
        with self.assertRaisesRegex(ValueError,'budget'):f.jam_budget(f.evaluation_contexts('vs_4bet_jam'),labels,n,9*n)
        with self.assertRaises(ValueError):f.evaluation_contexts('unknown')
    def test_wrong_branch_refused_before_transport(self):
        with patch.dict(os.environ,{'GITHUB_REPOSITORY':a.gate.REPO,'GITHUB_EVENT_NAME':'push',
             'GITHUB_REF':'refs/heads/fix/gto-pr120-privacy-isolated-20261211','GITHUB_SHA':'a'*40',
             'GTO_PR120_APPROVED_READ_SHA':'a'*40,'GH_TOKEN':'test-only'},clear=True),patch.object(a,'ReadOnlyTransport') as transport:
            with self.assertRaises(Blocked):a.run(17120101,'all')
            transport.assert_not_called()
