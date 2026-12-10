"""Independent 12-piece regression, no network/credential/asset access."""
import copy,json,os,re,unittest
from pathlib import Path
from unittest.mock import patch
from gto.qualification import readonly_privacy_pieces as p

EVIDENCE=dict(independently_unauthenticated=True,public_control_http=200,
              release_api_http=404,asset_api_http=404,asset_browser_http=404,
              core_rate_limit=60,request_authorization=False,cookie_jar=False)

def fixture():
    pin,target,shards,pieces=p.layout()
    receipts={(i,j):[dict(asset=copy.deepcopy(a),release_id=target['release_id'],evidence=dict(EVIDENCE)) for a in records]
              for group in pieces for i,j,records in group}
    return pin,receipts

class PrivacyPieces(unittest.TestCase):
    def test_exact_complete_low_headroom_assembly(self):
        pin,parts=fixture();rows,proof=p.combine(parts)
        self.assertEqual(len(parts),12)
        self.assertTrue(all(len(r)==3 for r in parts.values()))
        self.assertEqual([len(x) for x in rows],[9]*4)
        self.assertEqual([x['asset'] for x in proof],pin['assets'])
        self.assertEqual(sum(a['asset']['size'] for a in proof),1181078829)
        self.assertEqual(4+2*3,10)
    def test_no_missing_duplicate_or_disclosure(self):
        _,parts=fixture()
        for kind in ('missing','duplicate','wrong_id','public','rate_limit','authenticated'):
            q=copy.deepcopy(parts)
            if kind=='missing':q.pop((0,0))
            elif kind=='duplicate':q[0,0][0]=q[0,0][1]
            elif kind=='wrong_id':q[0,0][0]['release_id']=1
            elif kind=='public':q[0,0][0]['evidence']['asset_browser_http']=200
            elif kind=='rate_limit':q[0,0][0]['evidence']['asset_api_http']=403
            else:q[0,0][0]['evidence']['request_authorization']=True
            with self.subTest(kind=kind),self.assertRaises(p.gate.Blocked):p.combine(q)
    def test_single_piece_observes_only_three_exact_assets(self):
        _,target,_,pieces=p.layout()
        with patch.dict(os.environ,{},clear=True),patch.object(p.gate,'observe_many',return_value=[dict(EVIDENCE)]*3) as observe:
            rows=p.verify(2,1)
        self.assertEqual([x['asset'] for x in rows],pieces[2][1][2])
        args=observe.call_args.args[0]
        self.assertEqual([x['asset_id'] for x in args],[a['id'] for a in pieces[2][1][2]])
        with patch.dict(os.environ,{'GH_TOKEN':'test-only'},clear=True),patch.object(p.gate,'observe_many') as observe:
            with self.assertRaises(p.gate.Blocked):p.verify(2,1)
            observe.assert_not_called()
    def test_new_workflow_wires_every_piece_and_final_gate(self):
        root=Path(__file__).resolve().parents[2]
        w=(root/'.github/workflows/gto-pr120-approved-readonly.yml').read_text()
        names=[f'piece-{i}-{j}' for i in range(4) for j in range(3)]
        self.assertEqual(re.findall(r'^  (piece-[0-3]-[0-2]):$',w,re.M),names)
        self.assertIn('needs: ['+', '.join(names)+']',w)
        self.assertEqual(w.count('vars.GTO_PR120_APPROVED_READ_SHA == github.sha'),14)
        self.assertEqual(w.count('vars.GTO_PR120_APPROVED_LEARNING_SHA != github.sha'),14)
        self.assertIn('needs: [collect]',w)
        from gto.qualification.fixed_eval_plan import matrix
        self.assertEqual([dict(seed=int(s),task=t) for s,t in re.findall(r'^          - seed: (\d+)\n            task: ([\w-]+)
        for i in range(4):
            self.assertIn('needs.collect.outputs.receipts_'+str(i),w)
        self.assertEqual(w.count('contents: write'),1)
        self.assertEqual(w.count('GH_TOKEN:'),1)
,w,re.M)],matrix())
        for i in range(4):
            self.assertIn('needs.collect.outputs.receipts_'+str(i),w)
        self.assertEqual(w.count('contents: write'),1)
        self.assertEqual(w.count('GH_TOKEN:'),1)
