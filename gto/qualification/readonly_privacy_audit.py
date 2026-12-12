"""Independent exact read-only privacy audit of the pinned existing Draft.

The neutral job receives no authenticated token and never prints any response
body. Metadata only; a publicly accessible asset is a hard failure. A later
authorized reader must separately compare the live authenticated inventory.
"""
import json,os,sys
from pathlib import Path
from gto.qualification import draft_storage_gate as gate

ROOT=Path(__file__).parent
def pinned():
    p=json.loads((ROOT/'readonly_inventory_pins.json').read_text())
    target=json.loads((ROOT/'draft_storage_target.json').read_text())
    if (p['release_id']!=470806129 or p['release_id']!=target['release_id']
        or p['tag']!=gate.TAG or p['target']!='262f0ee5a16c292c8efd1dbd02ac2f2efc544ddf'):
        raise gate.Blocked('exact approved Draft identity')
    assets=p['assets']
    if (len(assets)!=36 or len({a['id'] for a in assets})!=36
        or len({a['name'] for a in assets})!=36 or sum(a['size'] for a in assets)!=1181078829):
        raise gate.Blocked('immutable pinned inventory changed')
    groups=[[a for a in assets if a['name'].startswith(f'seed-{s}-')] for s in gate.SEEDS]
    records=gate.forwarded_records(groups,target)
    probe=[a for a in assets if a['name']=='access-probe-20261206.json']
    if len(probe)!=1 or probe[0]['id']!=839072629 or probe[0]['size']!=148 or probe[0]['digest']!='sha256:227c800350da4a82c5b92bda3bef83a0dbd515cebc31e68d544d4a35a13c7215':
        raise gate.Blocked('immutable harmless probe metadata')
    if sorted(records+probe,key=lambda a:a['id'])!=assets:
        raise gate.Blocked('unrecognized pinned asset')
    return p,target,[assets[i::gate.SHARDS] for i in range(gate.SHARDS)]

def verify(index):
    if any(os.environ.get(k) for k in ('GH_TOKEN','GITHUB_TOKEN','ACTIONS_RUNTIME_TOKEN')):
        raise gate.Blocked('neutral observer must not receive credential')
    _,target,shards=pinned()
    return gate.verify_shard(shards,index,target)

def combined(receipts,inventory=None):
    p,target,shards=pinned()
    return gate.aggregate_shards(shards,receipts,target,p['assets'] if inventory is None else inventory)

def from_env():
    return [json.loads(os.environ[f'READONLY_PRIVACY_RECEIPTS_{i}']) for i in range(gate.SHARDS)]

def receipt(proofs):
    return dict(release_id=470806129,count=len(proofs),bytes=sum(p['asset']['size'] for p in proofs),
                all_api_denied=True,all_browser_denied=True,neutral_context=True,
                live_inventory_compared=False,asset_bytes_uploaded=0,formal_pass=False)

def cli():
    if len(sys.argv)==3 and sys.argv[1]=='shard':
        index=int(sys.argv[2]);proofs=verify(index)
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:
            f.write('receipts='+json.dumps(proofs,separators=(',',':'))+'\n')
        print('READONLY_PRIVACY_SHARD='+json.dumps(dict(shard=index,count=len(proofs),
            api_denied=True,browser_denied=True),sort_keys=True),flush=True)
    elif sys.argv[1:]==['aggregate']:
        print('READONLY_PRIVACY_TOTAL='+json.dumps(receipt(combined(from_env())),sort_keys=True),flush=True)
    else:raise SystemExit('explicit shard or aggregate required')

if __name__=='__main__':cli()
