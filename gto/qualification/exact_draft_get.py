"""GET-only Draft transport with exact endpoint allowlist and safe diagnostics.

A Draft may require a job token with Contents:write even for read access.
That permission must be separately authorized by the immutable read SHA.
This module does not grant it. It cannot issue repository mutation requests.
"""
import json,os,urllib.error,urllib.parse,urllib.request
from gto.qualification import draft_storage_gate as gate, snapshot_worker as old

def authorize_get(env):
    """Independent GET-only event gate; never widens the write transport.

    Preserve the existing dedicated push path. The newly supported dispatch path
    requires the separate exact nonterminal SHA, excluding old read/learning SHA.
    The enclosing approved_nonterminal_eval.authorize remains mandatory unchanged.
    """
    if (env.get('GITHUB_REPOSITORY')!=gate.REPO
        or env.get('GITHUB_REF')!='refs/heads/codex/c-native-hand169-bridge-20261023'
        or not env.get('GH_TOKEN')):
        raise gate.Blocked('approved dedicated GET runner only')
    event=env.get('GITHUB_EVENT_NAME')
    if event=='push':return
    sha=env.get('GITHUB_SHA','')
    if (event!='workflow_dispatch' or len(sha)!=40 or any(c not in '0123456789abcdef' for c in sha)
        or env.get('GTO_PR120_APPROVED_NONTERMINAL_SHA')!=sha
        or env.get('GTO_PR120_APPROVED_READ_SHA')==sha
        or env.get('GTO_PR120_APPROVED_LEARNING_SHA')==sha):
        raise gate.Blocked('GET dispatch requires separate exact nonterminal SHA approval')

def classify(error):
    # Only emit a fixed classification. Never emit response body, headers,
    # credentials, URLs or signed redirect locations.
    remaining=error.headers.get('X-RateLimit-Remaining','')
    retry=error.headers.get('Retry-After','')
    if error.code==429 or (error.code==403 and (remaining=='0' or retry)):
        return 'rate_limited'
    if error.code==401:return 'authentication_failed'
    if error.code==403:return 'draft_access_forbidden'
    if error.code==404:return 'draft_or_asset_not_accessible'
    return 'http_failure'

class ExactDraftGET(old.Transport):
    def __init__(self,assets):
        authorize_get(os.environ)
        self.token=os.environ['GH_TOKEN'];self.opener=urllib.request.build_opener(old.NoRedirect())
        base='https://api.github.com/repos/'+gate.REPO+'/releases/'
        self.metadata_url=base+str(old.RID)
        self.asset_urls={base+'assets/'+str(a['id']) for a in assets}
        if len(self.asset_urls)!=36:raise gate.Blocked('exact 36 asset allowlist required')

    def request(self,url,*,method='GET',data=None,length=None,accept='application/vnd.github+json'):
        if method!='GET' or data is not None or length is not None:
            raise gate.Blocked('read-only transport refuses mutation')
        is_asset=url in self.asset_urls
        if not ((url==self.metadata_url and accept=='application/vnd.github+json') or
                (is_asset and accept=='application/octet-stream')):
            raise gate.Blocked('exact pinned Draft GET endpoints only')
        headers={'Authorization':'Bearer '+self.token,'Accept':accept,
                 'User-Agent':'Poker-ID-PR120-approved-readonly'}
        try:
            return self.opener.open(urllib.request.Request(url,headers=headers,method='GET'),timeout=120)
        except urllib.error.HTTPError as error:
            if is_asset and error.code in (301,302,303,307,308):
                location=error.headers.get('Location','')
                p=urllib.parse.urlparse(location)
                if (p.scheme!='https' or p.hostname not in ('release-assets.githubusercontent.com','objects.githubusercontent.com')
                    or p.username is not None or p.password is not None or p.port not in (None,443)):
                    raise gate.Blocked('unexpected asset redirect') from None
                # No Authorization or cookies. No subsequent redirect.
                try:
                    return self.opener.open(urllib.request.Request(location,headers={'User-Agent':'Poker-ID-PR120-approved-readonly'},method='GET'),timeout=120)
                except Exception:raise gate.Blocked('signed asset GET failed; no URL logged') from None
            reason=classify(error)
            raise gate.Blocked('approved Draft GET HTTP '+str(error.code)+' '+reason) from None

    def upload(self,*args,**kwargs):
        raise gate.Blocked('read-only worker cannot publish assets')
