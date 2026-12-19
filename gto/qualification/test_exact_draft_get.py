"""Independent mock checks for the new exact transport, no live Draft reads."""
import io,os,unittest,urllib.error
from email.message import Message
from unittest.mock import Mock,patch
from gto.qualification import exact_draft_get as t,readonly_privacy_audit as p
from gto.qualification.draft_storage_gate import Blocked

def http(code,**headers):
    h=Message()
    for k,v in headers.items():h[k]=v
    return urllib.error.HTTPError('https://example.invalid/redacted',code,'redacted',h,io.BytesIO(b'never log this'))

class ExactDraftGETTests(unittest.TestCase):
    def setUp(self):
        pin,_,_=p.pinned()
        with patch.dict(os.environ,dict(GITHUB_REPOSITORY=t.gate.REPO,GITHUB_EVENT_NAME='push',
             GITHUB_REF='refs/heads/codex/c-native-hand169-bridge-20261023',GH_TOKEN='mock-token-only'),clear=True):
            self.c=t.ExactDraftGET(pin['assets'])
        self.c.opener=Mock()
        self.a=next(iter(self.c.asset_urls))
    def test_exact_endpoint_and_method_only(self):
        for url,kw in [(self.c.metadata_url,{'method':'POST'}),(self.a,{'method':'DELETE'}),
                      (self.a,{'data':b'no'}),(self.a+'?x=1',{'accept':'application/octet-stream'}),
                      ('https://api.github.com/repos/'+t.gate.REPO+'/releases/1',{}),
                      (self.a,{}),(self.c.metadata_url,{'accept':'application/octet-stream'})]:
            with self.subTest(url=url,kw=kw),self.assertRaises(Blocked):self.c.request(url,**kw)
        self.c.opener.open.assert_not_called()
        with self.assertRaises(Blocked):self.c.upload(None)
    def test_safe_403_diagnostics(self):
        for code,headers,reason in [(403,{},'draft_access_forbidden'),
          (403,{'X-RateLimit-Remaining':'0'},'rate_limited'),(429,{},'rate_limited'),
          (401,{},'authentication_failed'),(404,{},'draft_or_asset_not_accessible')]:
            self.c.opener.open.side_effect=http(code,**headers)
            with self.assertRaisesRegex(Blocked,reason):self.c.request(self.c.metadata_url)
    def test_redirect_is_credential_free_and_single_hop(self):
        self.c.opener.open.side_effect=[http(302,Location='https://release-assets.githubusercontent.com/pinned?private=1'),Mock()]
        self.c.request(self.a,accept='application/octet-stream')
        first,second=[x.args[0] for x in self.c.opener.open.call_args_list]
        self.assertEqual(first.get_method(),'GET');self.assertEqual(second.get_method(),'GET')
        self.assertTrue(first.has_header('Authorization'))
        self.assertFalse(second.has_header('Authorization'));self.assertFalse(second.has_header('Cookie'))
        self.c.opener.reset_mock()
        self.c.opener.open.side_effect=http(302,Location='https://example.invalid/pinned')
        with self.assertRaisesRegex(Blocked,'unexpected asset redirect'):self.c.request(self.a,accept='application/octet-stream')
        self.assertEqual(self.c.opener.open.call_count,1)
    def test_metadata_redirect_denied(self):
        self.c.opener.open.side_effect=http(302,Location='https://release-assets.githubusercontent.com/pinned')
        with self.assertRaises(Blocked):self.c.request(self.c.metadata_url)
        self.assertEqual(self.c.opener.open.call_count,1)
