"""Offline display contract and existing TypeScript verified-boundary tests."""
import copy,hashlib,json,os,shutil,subprocess,unittest
from pathlib import Path
from gto.hand169 import CLASSES
from gto.native.training import NativeGame
from gto.qualification.build import load
from gto.qualification import release_query_payload as p

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class ReleasePayload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules,cls.native=load(os.environ['QUALIFICATION_BUILD'])
        cls.build=hashlib.sha256(Path(cls.native.__file__).read_bytes()).hexdigest()
    def args(self,stage='rfi',prefix=(),n=2,game=None):
        g=NativeGame([100]*n) if game is None else game
        state=self.native.NativeState(g)
        for c in range(2*n):state.apply_action(c)
        for a in prefix:state.apply_action(a)
        actions=state.legal_actions()
        ident=dict(policy_digest='a'*64,source_sha256='b'*64,build_sha256=self.build,
                   config_sha256=hashlib.sha256(g._public_config_json.encode()).hexdigest())
        rows={h:[1 if a==1 else 0 for a in actions] for h in CLASSES}
        args=dict(stage=stage,prefix=prefix,identity=ident,expected_identity=copy.deepcopy(ident),frequencies=rows,reach_mass={h:1 for h in CLASSES},mode='mtt')
        return g,args
    def preview(self,**kw):
        g,a=self.args(**kw);return p.prepare(self.native,g,**a)
    def test_four_stages_native_legal_actions_and_169_rows(self):
        for stage,prefix in [('rfi',()),('vs_open',(9,)),('vs_3bet',(8,23)),('vs_4bet',(8,23,44))]:
            out=self.preview(stage=stage,prefix=prefix)
            self.assertEqual(out['coverage']['hands'],169)
            self.assertEqual(sum(x['combinations'] for x in out['hands'].values()),1326)
            self.assertEqual(out['query']['history'],list(prefix))
            self.assertFalse(out['ordinary_registry_admission']);self.assertFalse(out['equilibriumVerified'])
            self.assertEqual(out['formal_precision_cells'],0)
            self.assertEqual(out['actual_cell_status_counts']['UNMEASURED'],169*out['coverage']['legal_actions'])
    def test_all_player_counts_and_position_labels(self):
        for n in range(2,10):
            out=self.preview(n=n)
            self.assertEqual(len(out['query']['seat_labels']),n)
            self.assertEqual(out['query']['position'],p.positions(n)[out['query']['actor']])
        self.assertEqual(p.positions(2),['BTN / SB','BB'])
        self.assertEqual(p.positions(9)[2],'UTG')
        with self.assertRaises(ValueError):self.preview(stage='rfi',prefix=(1,))
    def test_unequal_nine_native_rules_no_formal_adoption(self):
        g=NativeGame([100,90,80,70,60,50,40,30,20],bba=2,rake_num=1,rake_den=20)
        g,a=self.args(game=g,n=9);a['mode']='ring';out=p.prepare(self.native,g,**a)
        self.assertEqual(out['query']['players'],9);self.assertEqual(out['query']['bb_ante_bb'],'1')
        self.assertEqual(out['query']['stacks_bb'],['50','45','40','35','30','25','20','15','10'])
        self.assertFalse(out['formal_profile_approved'])
    def test_actual_zero_reach_is_null_but_counterfactual_separate(self):
        g,a=self.args();a['reach_mass']['AA']=0
        a['ev_evidence']=dict(identity=a['identity'],prefix=[],stage='rfi',hands={'AA':{'counterfactual':{'1':dict(target='counterfactual',status='EXACT',value_bb='3/2',interval_bb=['3/2','3/2'])}}})
        out=p.prepare(self.native,g,**a)
        self.assertIsNone(out['hands']['AA']['ev']['actual']['1']['value_bb'])
        self.assertEqual(out['hands']['AA']['ev']['actual']['1']['status'],'ZERO_REACH')
        self.assertEqual(out['hands']['AA']['ev']['counterfactual']['1']['value_bb'],'3/2')
        a['ev_evidence']['hands']['AA']['actual']={'1':dict(target='actual',status='EXACT',value_bb=0,interval_bb=[0,0])}
        with self.assertRaises(ValueError):p.prepare(self.native,g,**a)
    def test_measured_ev_does_not_manufacture_formal_precision(self):
        g,a=self.args();a['ev_evidence']=dict(identity=a['identity'],prefix=[],stage='rfi',hands={'AA':{'actual':{'1':dict(target='actual',status='MEASURED',value_bb=1,interval_bb=['0.96','1.04'],evidence_scope='finite_catalog')}}})
        out=p.prepare(self.native,g,**a);cell=out['hands']['AA']['ev']['actual']['1']
        self.assertEqual(cell['evidence_scope'],'finite_catalog');self.assertFalse(cell['formal_precision_verified'])
        self.assertEqual(out['formal_precision_cells'],0)
    def test_identity_stage_missing_rows_and_illegal_action_fail_closed(self):
        g,a=self.args()
        for key in p.IDENTITY:
            b=copy.deepcopy(a);b['identity'][key]='c'*64
            with self.assertRaises(ValueError):p.prepare(self.native,g,**b)
        b=copy.deepcopy(a);b['expected_identity']['build_sha256']=b['identity']['build_sha256']='c'*64
        with self.assertRaises(ValueError):p.prepare(self.native,g,**b)
        b=copy.deepcopy(a);del b['frequencies']['AA']
        with self.assertRaises(ValueError):p.prepare(self.native,g,**b)
        b=copy.deepcopy(a);b['frequencies']['AA']=[1]
        with self.assertRaises(ValueError):p.prepare(self.native,g,**b)
        b=copy.deepcopy(a);b['stage']='vs_open'
        with self.assertRaises(ValueError):p.prepare(self.native,g,**b)
        b=copy.deepcopy(a);b['ev_evidence']=dict(identity=b['identity'],prefix=[],stage='rfi',hands={'AA':{'actual':{'9999':dict(target='actual',status='UNKNOWN')}}})
        with self.assertRaises(ValueError):p.prepare(self.native,g,**b)
    def test_ev_identity_and_target_mismatch_rejected(self):
        g,a=self.args();a['ev_evidence']=dict(identity=dict(a['identity'],source_sha256='c'*64),prefix=[],stage='rfi',hands={})
        with self.assertRaises(ValueError):p.prepare(self.native,g,**a)
        a['ev_evidence']['identity']=a['identity'];a['ev_evidence']['hands']={'AA':{'actual':{'1':dict(target='counterfactual',status='EXACT',value_bb=0,interval_bb=[0,0])}}}
        with self.assertRaises(ValueError):p.prepare(self.native,g,**a)
    def test_exact_preview_lookup_content_and_condition_bound(self):
        out=self.preview();query=dict(identity=out['identity'],stage='rfi',prefix=(),mode='mtt')
        self.assertIs(p.find_preview(out,**query),out)
        for key,value in [('stage','vs_open'),('mode','ring'),('prefix',(9,))]:
            self.assertIsNone(p.find_preview(out,**dict(query,**{key:value})))
        altered=copy.deepcopy(out);altered['hands']['AA']['frequencies'][0]='1'
        self.assertIsNone(p.find_preview(altered,**query))
        altered=copy.deepcopy(out);altered['ordinary_registry_admission']=True
        self.assertIsNone(p.find_preview(altered,**query))
    def test_existing_typescript_registry_rejects_preview_even_if_promoted_by_json_flags(self):
        root=Path(os.environ.get('POKERID_UI_ROOT',Path(__file__).resolve().parents[2]))
        module=root/'src/gto/rangeCatalog.ts'
        if not module.is_file():self.skipTest('existing UI sources not present in overlay; set POKERID_UI_ROOT')
        if not shutil.which('node'):self.skipTest('Node native TypeScript support unavailable')
        version=subprocess.run(['node','--version'],text=True,capture_output=True,check=True,timeout=5).stdout.strip().lstrip('v').split('.')
        if tuple(map(int,version[:2]))<(22,18):self.skipTest('Node >=22.18 required for existing TypeScript boundary test')
        out=self.preview();out['equilibriumVerified']=True;out['ordinary_registry_admission']=True
        js="import fs from 'node:fs'; const {validateVerifiedRange}=await import(process.argv[1]);const x=JSON.parse(fs.readFileSync(0,'utf8'));if(validateVerifiedRange(x,{})!==null)process.exit(2);console.log('existing verified registry rejects research transport');"
        result=subprocess.run(['node','--input-type=module','-e',js,module.as_uri()],input=json.dumps(out),text=True,capture_output=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr);self.assertIn('rejects research',result.stdout)

if __name__=='__main__':unittest.main()
