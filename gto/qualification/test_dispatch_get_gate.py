"""Isolated candidate only: no real environment edits, network or asset reads."""
import ast,copy,io,json,re,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
from gto.qualification import exact_draft_get as proposal,snapshot_worker as write,approved_nonterminal_eval as entry
from gto.qualification.test_readonly_workflow_gate import fixture
from gto.qualification.draft_storage_gate import Blocked
def workflow_condition(env):
    """Interpret only boolean/eq operands from the actual evaluate.if text."""
    workflow=Path(__file__).resolve().parents[2]/'.github/workflows/gto-pr120-nonterminal-pilot.yml'
    block=workflow.read_text().split('  evaluate:\n',1)[1]
    expression=re.search(r'^    if: (.+)$',block,re.M).group(1)
    bindings={
      'github.repository':env.get('GITHUB_REPOSITORY',''),'github.event_name':env.get('GITHUB_EVENT_NAME',''),
      'github.ref':env.get('GITHUB_REF',''),'github.sha':env.get('GITHUB_SHA',''),
      'vars.GTO_PR120_APPROVED_NONTERMINAL_SHA':env.get('GTO_PR120_APPROVED_NONTERMINAL_SHA',''),
      'vars.GTO_PR120_APPROVED_READ_SHA':env.get('GTO_PR120_APPROVED_READ_SHA',''),
      'vars.GTO_PR120_APPROVED_LEARNING_SHA':env.get('GTO_PR120_APPROVED_LEARNING_SHA','')}
    names={}
    for index,key in enumerate(sorted(bindings,key=len,reverse=True)):
        name='binding_'+str(index);names[name]=bindings[key];expression=expression.replace(key,name)
    tree=ast.parse(expression.replace('&&',' and ').replace('||',' or '),mode='eval')
    def walk(node):
        if isinstance(node,ast.Expression):return walk(node.body)
        if isinstance(node,ast.Name):return names[node.id]
        if isinstance(node,ast.Constant) and isinstance(node.value,(str,bool)):return node.value
        if isinstance(node,ast.BoolOp):
            values=[bool(walk(x)) for x in node.values]
            if isinstance(node.op,ast.And):return all(values)
            if isinstance(node.op,ast.Or):return any(values)
        if isinstance(node,ast.Compare) and len(node.ops)==len(node.comparators)==1:
            left,right=walk(node.left),walk(node.comparators[0])
            if isinstance(node.ops[0],ast.Eq):return left==right
            if isinstance(node.ops[0],ast.NotEq):return left!=right
        raise ValueError('workflow condition outside explicit boolean comparison grammar')
    return bool(walk(tree))

class DispatchGETGate(unittest.TestCase):
    def env(self,event='workflow_dispatch'):
        return dict(GITHUB_REPOSITORY=proposal.gate.REPO,GITHUB_REF='refs/heads/codex/c-native-hand169-bridge-20261023',GITHUB_EVENT_NAME=event,GITHUB_SHA='a'*40,GTO_PR120_APPROVED_NONTERMINAL_SHA='a'*40,GH_TOKEN='fixture-not-a-credential')
    def assets(self):return [dict(id=i) for i in range(36)]
    def client(self,env):
        # Replace only candidate module binding, never the process environment.
        with patch.object(proposal,'os',SimpleNamespace(environ=env)),patch.object(proposal.urllib.request,'build_opener',return_value=Mock()):
            return proposal.ExactDraftGET(self.assets())
    def test_dispatch_with_exact_nonterminal_approval_initializes_without_write_super(self):
        with patch.object(write.Transport,'__init__',side_effect=AssertionError('write initializer must not run')):
            c=self.client(self.env())
        self.assertEqual(len(c.asset_urls),36)
        c.request(c.metadata_url);request=c.opener.open.call_args.args[0]
        self.assertEqual(request.get_method(),'GET')
    def test_dispatch_bad_event_sha_branch_repo_or_conflicting_approval_rejected(self):
        bad=[{'GITHUB_EVENT_NAME':'pull_request'},{'GITHUB_EVENT_NAME':'schedule'}, {'GITHUB_SHA':'z'*40},
             {'GITHUB_SHA':'a'*39},{'GITHUB_SHA':'b'*40},{'GTO_PR120_APPROVED_NONTERMINAL_SHA':''},
             {'GTO_PR120_APPROVED_READ_SHA':'a'*40},{'GTO_PR120_APPROVED_LEARNING_SHA':'a'*40},
             {'GITHUB_REF':'refs/heads/main'},{'GITHUB_REPOSITORY':'other/repo'},{'GH_TOKEN':''}]
        for change in bad:
            with self.subTest(change=change),self.assertRaises(Blocked):proposal.authorize_get(dict(self.env(),**change))
    def test_original_nonterminal_exact_sha_authorize_unchanged(self):
        for event in ('push','workflow_dispatch'):
            env=self.env(event);entry.authorize(env)
            for change in ({'GITHUB_SHA':'b'*40},{'GTO_PR120_APPROVED_NONTERMINAL_SHA':''},{'GTO_PR120_APPROVED_READ_SHA':'a'*40},{'GTO_PR120_APPROVED_LEARNING_SHA':'a'*40}):
                with self.subTest(event=event,change=change),self.assertRaises(Blocked):entry.authorize(dict(env,**change))
    def test_write_transport_is_still_push_only(self):
        with patch.object(write,'os',SimpleNamespace(environ=self.env())),self.assertRaises(Blocked):write.Transport()
        with patch.object(write,'os',SimpleNamespace(environ=self.env('push'))),patch.object(write.urllib.request,'build_opener',return_value=Mock()):
            self.assertIsInstance(write.Transport(),write.Transport)
    def test_all_mutations_and_nonpinned_endpoints_block_before_http(self):
        c=self.client(self.env());asset=next(iter(c.asset_urls))
        for url,kwargs in [(c.metadata_url,{'method':'POST'}),(asset,{'method':'PUT'}),(asset,{'method':'DELETE'}),(asset,{'method':'PATCH'}),(asset,{'data':b'blocked'}),(asset,{'length':1}),(asset+'?name=overwrite',{'accept':'application/octet-stream'}),('https://uploads.github.com/repos/'+proposal.gate.REPO+'/releases/470806129/assets',{'method':'POST'})]:
            with self.subTest(kwargs=kwargs),self.assertRaises(Blocked):c.request(url,**kwargs)
        with self.assertRaises(Blocked):c.upload(None)
        c.opener.open.assert_not_called()
    def test_legacy_push_get_constructor_path_retained(self):
        c=self.client(self.env('push'));self.assertEqual(len(c.asset_urls),36)
        self.assertIsNotNone(c.opener)
        self.assertIn("GITHUB_EVENT_NAME')!='push'",Path(write.__file__).read_text())

    def test_actual_workflow_authorize_constructor_metadata_inventory_chain(self):
        _,_,metadata,receipts_env=fixture()
        for event in ('push','workflow_dispatch'):
            for seed in entry.gate.SEEDS:
                env=dict(self.env(event),**receipts_env)
                self.assertTrue(workflow_condition(env));entry.authorize(env)
                opener=Mock();opener.open.side_effect=lambda *args,**kwargs:io.BytesIO(json.dumps(metadata).encode())
                with patch.object(entry,'os',SimpleNamespace(environ=env)),patch.object(proposal,'os',SimpleNamespace(environ=env)),patch.object(proposal.urllib.request,'build_opener',return_value=opener):
                    client=entry.ReadOnlyTransport()
                    actual_metadata=client.metadata()
                    planned=entry.previous.inventory_guard(actual_metadata,env,seed)
                self.assertEqual(len(planned),9 if seed==17120101 else 8)
                self.assertTrue(all(record['id']==asset['id'] for record,asset in planned))
                self.assertEqual(opener.open.call_count,1)
                request=opener.open.call_args.args[0]
                self.assertEqual(request.get_method(),'GET');self.assertEqual(request.full_url,client.metadata_url)
    def test_workflow_and_python_approval_reject_same_unapproved_events_and_sha(self):
        for change in ({'GITHUB_EVENT_NAME':'pull_request'},{'GITHUB_EVENT_NAME':'schedule'},{'GITHUB_SHA':'b'*40},
                       {'GTO_PR120_APPROVED_NONTERMINAL_SHA':''},{'GTO_PR120_APPROVED_READ_SHA':'a'*40},
                       {'GTO_PR120_APPROVED_LEARNING_SHA':'a'*40},{'GITHUB_REF':'refs/heads/main'}):
            env=dict(self.env(),**change)
            with self.subTest(change=change):
                self.assertFalse(workflow_condition(env))
                with self.assertRaises(Blocked):entry.authorize(env)
                with self.assertRaises(Blocked):proposal.authorize_get(env)
    def test_actual_metadata_inventory_chain_rejects_mutation_without_asset_get(self):
        _,_,metadata,receipts_env=fixture();env=dict(self.env(),**receipts_env)
        for kind in ('size','digest','missing','published'):
            changed=copy.deepcopy(metadata)
            if kind=='size':changed['assets'][0]['size']+=1
            elif kind=='digest':changed['assets'][0]['digest']='sha256:'+'f'*64
            elif kind=='missing':changed['assets'].pop()
            else:changed['draft']=False
            opener=Mock();opener.open.return_value=io.BytesIO(json.dumps(changed).encode())
            with self.subTest(kind=kind),patch.object(entry,'os',SimpleNamespace(environ=env)),patch.object(proposal,'os',SimpleNamespace(environ=env)),patch.object(proposal.urllib.request,'build_opener',return_value=opener):
                client=entry.ReadOnlyTransport()
                with self.assertRaises(Blocked):entry.previous.inventory_guard(client.metadata(),env,entry.gate.SEEDS[0])
                self.assertEqual(opener.open.call_count,1)
                self.assertEqual(opener.open.call_args.args[0].full_url,client.metadata_url)

if __name__=='__main__':unittest.main()
