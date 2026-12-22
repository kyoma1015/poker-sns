"""Four neutral CLI jobs -> complete read-only inventory join; no live I/O."""
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

from gto.qualification import draft_storage_gate as gate


class PrivacyCLI(unittest.TestCase):
    def test_four_outputs_and_exact_join(self):
        target = json.loads(Path(gate.__file__).with_name('draft_storage_target.json').read_text())
        groups = [[copy.deepcopy(a)] for a in target['baselines']]
        for j, seed in enumerate(gate.SEEDS):
            for i in range((17,16)[j]):
                name=f'seed-{seed}-synthetic-{i}'
                groups[j].append(dict(id=100+j*100+i,name=name,size=1,digest='sha256:'+'1'*64,
                                      browser_download_url=f'https://github.com/{gate.REPO}/releases/download/draft/{name}'))
        raw=json.dumps({'kind':'non-sensitive access-control probe; NOT a strategy','repo':gate.REPO,'approved_release':gate.TAG},sort_keys=True).encode()+b'\n'
        digest=hashlib.sha256(raw).hexdigest()
        browser=f'https://github.com/{gate.REPO}/releases/download/draft/access-probe-20261206.json'
        probe=dict(independently_unauthenticated=True,public_control_http=200,release_api_http=404,asset_api_http=404,asset_browser_http=404,
                   authenticated_download_http=200,existing_probe_reused=True,readback_SHA_exact=True,
                   probe_bytes=len(raw),probe_sha256=digest,probe_asset_id=999,browser_url=browser)
        records=groups[0]+groups[1]+[dict(id=999,name='access-probe-20261206.json',size=len(raw),digest='sha256:'+digest,browser_download_url=browser)]
        env={f'APPROVED_ASSETS_{seed}':json.dumps(groups[i]) for i,seed in enumerate(gate.SEEDS)}
        env['TRUSTED_PROBE_EVIDENCE']=json.dumps(probe)
        calls=[]
        class Response(io.BytesIO):status=200
        class Opener:
            def open(self,request,timeout):
                u=request.full_url;calls.append(u)
                if u.endswith('/rate_limit'):
                    return Response(b'{"resources":{"core":{"limit":60,"remaining":60}}}')
                if u.endswith('/poker-sns'):return Response(b'{}')
                raise urllib.error.HTTPError(u,404,'missing',{},io.BytesIO(b''))
        release_url=f'https://api.github.com/repos/{gate.REPO}/releases/{target["release_id"]}'
        release=dict(id=target['release_id'],tag_name=gate.TAG,target_commitish='262f0ee5a16c292c8efd1dbd02ac2f2efc544ddf',draft=True,published_at=None,url=release_url,assets_url=release_url+'/assets')
        def cli(args,values):
            with patch.dict(os.environ,values,clear=True),patch('sys.argv',['draft_storage_gate',*args]),contextlib.redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(SystemExit) as exited:
                    runpy.run_path(gate.__file__,run_name='__main__')
                self.assertEqual(exited.exception.code,0)
            return out.getvalue()
        with tempfile.TemporaryDirectory() as tmp,patch('urllib.request.build_opener',return_value=Opener()):
            for i in range(4):
                output=Path(tmp)/str(i)
                cli(['--verify-forwarded-assets'],dict(env,PRIVACY_SHARD=str(i),GITHUB_OUTPUT=str(output)))
                receipts=output.read_text().split('=',1)[1]
                self.assertEqual(len(json.loads(receipts)),9)
                env[f'PRIVACY_RECEIPTS_{i}']=receipts
        self.assertEqual(sum(u.endswith('/rate_limit') for u in calls),4)
        self.assertEqual(sum('/releases/assets/' in u for u in calls),36)
        self.assertEqual(sum('/releases/download/' in u for u in calls),36)
        def gh(args,text):
            return json.dumps([records[:20],records[20:]]) if '--paginate' in args else json.dumps(release)
        with patch('subprocess.check_output',side_effect=gh) as reader:
            report=cli(['--aggregate-forwarded-assets'],env)
            self.assertEqual(reader.call_count,2)
        self.assertEqual(report.count('ACTUAL_SNAPSHOT_ANONYMOUS_DENIAL='),36)
        summary=json.loads(report.split('ALL_DRAFT_ASSETS_ANONYMOUS_DENIAL=',1)[1])
        self.assertEqual(summary['count'],36)
        self.assertEqual(summary['bytes'],sum(a['size'] for a in records))
        broken=dict(env,PRIVACY_RECEIPTS_2='[]')
        with patch('subprocess.check_output',side_effect=gh),patch.dict(os.environ,broken,clear=True),patch('sys.argv',['draft_storage_gate','--aggregate-forwarded-assets']),contextlib.redirect_stdout(io.StringIO()) as out:
            # runpy defines Blocked in __main__, not the imported module.
            with self.assertRaisesRegex(ValueError,'missing or extra shard receipts'):
                runpy.run_path(gate.__file__,run_name='__main__')
            self.assertNotIn('ALL_DRAFT_ASSETS_ANONYMOUS_DENIAL=',out.getvalue())
