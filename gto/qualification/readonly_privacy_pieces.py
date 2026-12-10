"""Fine-grained neutral privacy checks for low anonymous API headroom.

Each original nine-asset group is split into three independent three-asset
jobs. The old exact all-asset aggregator remains the final authority.
No authentication, proxy bypass, new assets or protected transfer.
"""
import json,os,sys
from gto.qualification import readonly_privacy_audit as original
from gto.qualification import draft_storage_gate as gate

PARTS=3

def layout():
    p,target,shards=original.pinned()
    pieces=[[(i,j,records[j::PARTS]) for j in range(PARTS)] for i,records in enumerate(shards)]
    if any(len(records)!=3 for group in pieces for _,_,records in group):
        raise gate.Blocked('exact 12 independent three-asset groups')
    return p,target,shards,pieces

def verify(i,j):
    if any(os.environ.get(k) for k in ('GH_TOKEN','GITHUB_TOKEN','ACTIONS_RUNTIME_TOKEN')):
        raise gate.Blocked('neutral observer must not receive credential')
    if type(i) is not int or type(j) is not int or not 0<=i<gate.SHARDS or not 0<=j<PARTS:
        raise gate.Blocked('valid independent piece')
    _,target,_,pieces=layout()
    records=pieces[i][j][2]
    targets=[dict(target,asset_id=a['id'],browser_url=a['browser_download_url']) for a in records]
    proofs=list(gate.observe_many(targets,wait_budget_seconds=3700))
    if len(proofs)!=len(records):raise gate.Blocked('incomplete independent piece')
    out=[]
    for asset,proof in zip(records,proofs):
        gate.anonymous(proof,require_asset=True)
        out.append(dict(asset=asset,release_id=target['release_id'],evidence=proof))
    return out

def combine(parts):
    _,target,shards,pieces=layout()
    if not isinstance(parts,dict) or set(parts)!={(i,j) for i in range(gate.SHARDS) for j in range(PARTS)}:
        raise gate.Blocked('all 12 independent pieces required')
    receipts=[]
    for i,group in enumerate(pieces):
        by_id={}
        for _,j,records in group:
            rows=parts[i,j]
            if not isinstance(rows,list) or len(rows)!=len(records):
                raise gate.Blocked('missing or extra piece receipts')
            for asset,proof in zip(records,rows):
                if not isinstance(proof,dict) or proof.get('asset')!=asset or proof.get('release_id')!=target['release_id'] or asset['id'] in by_id:
                    raise gate.Blocked('exact independent piece identity required')
                by_id[asset['id']]=proof
        receipts.append([by_id[a['id']] for a in shards[i]])
    proof=original.combined(receipts)
    if len(proof)!=36:raise gate.Blocked('complete pinned inventory proof required')
    return receipts,proof

def cli():
    if len(sys.argv)==4 and sys.argv[1]=='piece':
        i,j=map(int,sys.argv[2:]);rows=verify(i,j)
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:
            f.write('receipts='+json.dumps(rows,separators=(',',':'))+'\n')
        print('READONLY_PRIVACY_PIECE='+json.dumps(dict(group=i,part=j,count=len(rows),api_denied=True,browser_denied=True),sort_keys=True),flush=True)
    elif sys.argv[1:]==['collect']:
        parts={(i,j):json.loads(os.environ[f'READONLY_PRIVACY_PIECE_{i}_{j}'])
               for i in range(gate.SHARDS) for j in range(PARTS)}
        receipts,proof=combine(parts)
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:
            for i,rows in enumerate(receipts):
                f.write(f'receipts_{i}='+json.dumps(rows,separators=(',',':'))+'\n')
        print('READONLY_PRIVACY_TOTAL='+json.dumps(original.receipt(proof),sort_keys=True),flush=True)
    else:raise SystemExit('explicit piece or collect required')

if __name__=='__main__':cli()
