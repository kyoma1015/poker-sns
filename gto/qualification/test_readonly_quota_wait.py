"""New offline tests for quota reset handling, not a live privacy receipt."""
import io,json,os,unittest,urllib.error
from email.message import Message
from unittest.mock import patch
from gto.qualification import draft_storage_gate as g

ROOT='https://api.github.com/repos/'+g.REPO
RATE='https://api.github.com/rate_limit'
REL=ROOT+'/releases/470806129'
ASSET=ROOT+'/releases/assets/839072629'
BROWSER='https://github.com/'+g.REPO+'/releases/download/'+g.TAG+'/access-probe-20261206.json'
TARGET=dict(release_id=470806129,asset_id=839072629,browser_url=BROWSER)

class Response(io.BytesIO):
    def __init__(self,status,body=b''):
        super().__init__(body);self.status=status

class Clock:
    def __init__(self):self.now=1000.;self.waits=[]
    def sleep(self,n):self.waits.append(n);self.now+=n

def rate(remaining,reset=1010,limit=60):
    return Response(200,json.dumps(dict(resources=dict(core=dict(limit=limit,remaining=remaining,reset=reset)))).encode())

def limited(url,reset=1010):
    headers=Message();headers['X-RateLimit-Remaining']='0';headers['X-RateLimit-Reset']=str(reset)
    return urllib.error.HTTPError(url,403,'limited',headers,io.BytesIO(b'rate limit'))

class QuotaWait(unittest.TestCase):
    def execute(self,script,*,budget=3700):
        self.clock=Clock();self.calls=[]
        pending=list(script)
        def request(req,timeout):
            self.calls.append(req.full_url)
            self.assertFalse(req.has_header('Authorization'))
            self.assertFalse(req.has_header('Cookie'))
            if not pending:self.fail('unexpected network request')
            url,obj=pending.pop(0);self.assertEqual(req.full_url,url)
            if isinstance(obj,Exception):raise obj
            return obj
        from types import SimpleNamespace
        with patch.dict(os.environ,{},clear=True), \
             patch('urllib.request.build_opener',return_value=SimpleNamespace(open=request)), \
             patch('time.time',side_effect=lambda:self.clock.now), \
             patch('time.monotonic',side_effect=lambda:self.clock.now), \
             patch('time.sleep',side_effect=self.clock.sleep):
            try:return list(g.observe_many([TARGET],wait_budget_seconds=budget))
            finally:self.unused=len(pending)
    def normal_tail(self):
        return [(ROOT,Response(200)),(REL,Response(404)),(ASSET,Response(404)),(BROWSER,Response(404))]
    def test_preflight_wait_then_exact_checks_once(self):
        rows=self.execute([(RATE,rate(2)),(RATE,rate(60))]+self.normal_tail())
        self.assertEqual(self.clock.waits,[12.]);self.assertEqual(self.calls,[RATE,RATE,ROOT,REL,ASSET,BROWSER])
        self.assertEqual(self.unused,0);g.anonymous(rows[0],require_asset=True)
    def test_rate_limit_mid_batch_resumes_only_failed_request(self):
        rows=self.execute([(RATE,rate(60)),(ROOT,Response(200)),(REL,Response(404)),
                           (ASSET,limited(ASSET)),(ASSET,Response(404)),(BROWSER,Response(404))])
        self.assertEqual(self.calls,[RATE,ROOT,REL,ASSET,ASSET,BROWSER])
        self.assertEqual(len(self.clock.waits),1);self.assertEqual(self.unused,0)
        g.anonymous(rows[0],require_asset=True)
    def test_deadline_and_default_fail_closed(self):
        for budget in (0,5):
            with self.subTest(budget=budget),self.assertRaises(g.Blocked):
                self.execute([(RATE,rate(2,reset=1010))],budget=budget)
            self.assertEqual(self.calls,[RATE]);self.assertEqual(self.clock.waits,[])
    def test_no_valid_reset_or_authenticated_budget_refused(self):
        for response in (rate(2,reset=None),rate(60,limit=5000)):
            with self.assertRaises(g.Blocked):self.execute([(RATE,response)])
            self.assertEqual(self.clock.waits,[])
    def test_forbidden_not_a_privacy_pass(self):
        rows=self.execute([(RATE,rate(60)),(ROOT,Response(200)),(REL,Response(404)),
                           (ASSET,Response(403)),(BROWSER,Response(404))])
        with self.assertRaises(g.Blocked):g.anonymous(rows[0],require_asset=True)
        self.assertEqual(self.clock.waits,[])
