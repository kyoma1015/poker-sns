"""Exact candidate-tree identity, not solver quality or execution approval."""
import hashlib
import subprocess
from pathlib import Path


def blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()


def verify(root,base,changed,migration,pins):
    root=Path(root).resolve()
    if not pins or set(pins)&set(migration) or set(changed)!=set(migration)|set(pins):
        raise ValueError('unexpected change outside exact candidate bundle')
    def git(*args):return subprocess.check_output(['git',*args],cwd=root)
    for name,want in sorted(pins.items()):
        rel=Path(name)
        if rel.is_absolute() or '..' in rel.parts or not rel.parts:raise ValueError('unsafe candidate path')
        path=root/rel
        if not path.is_file() or path.resolve()!=path:raise ValueError('missing or redirected candidate file: '+name)
        if blob(path.read_bytes())!=want:raise ValueError('candidate blob differs: '+name)
        old=git('ls-tree',base,'--',name).split()
        mode=old[0] if old else b'100644'
        staged=git('ls-files','-s','--',name).split()
        if mode not in (b'100644',b'100755') or len(staged)!=4 or staged[0]!=mode or staged[2]!=b'0':
            raise ValueError('candidate index mode differs: '+name)
        if staged[1].decode()!=want:raise ValueError('candidate staged blob differs: '+name)
        actual=b'100755' if path.stat().st_mode&0o100 else b'100644'
        if actual!=mode:raise ValueError('candidate working-tree mode differs: '+name)
