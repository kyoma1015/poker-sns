"""Whitelisted frozen-policy bundle. No environment, credentials, Git or DB dump.

The selected Game is stored by the existing parent-free numeric encoder. Frozen
Python policy tables preserve object references; large numeric arrays and native
Sparse state are separate exact bytes. Runtime modules are pinned source/binary
references, never module.__dict__ snapshots. Only our allowlisted constructors
can be invoked by the restricted reader, after the entire archive SHA is checked.
"""
import contextlib,ctypes,gc,hashlib,importlib,inspect,io,json,os,pickle,random,subprocess,sys,tarfile,threading,types
from pathlib import Path
import numpy as np
from gto.qualification import standalone_numeric as numeric,stream_numeric as streamed
from gto.qualification.policy import sha

MAX_MEMBER=32*1024**2
MAX_GRAPH=256*1024**2
FIELDS=streamed.FIELDS
_LOADER=None

def write_all(fd,data):
    view=memoryview(data)
    while view:
        n=os.write(fd,view)
        if not n:raise OSError('short RAM write')
        view=view[n:]
ATTRS={
 ('gto.qualification.br_support','Teacher'):set('old p nodes to_old to_new splits'.split()),
 ('gto.qualification.br_support','PriorRouter'):set('original native rules fallback stats new policy_digest'.split()),
 ('gto.qualification.cf_refine','Parent'):set('p nodes splits'.split()),
 ('gto.qualification.cf_refine','Policy'):set('base parent native rules stats policy_digest'.split()),
 ('gto.qualification.sampling_policy','Router'):set('base native rules known policy_digest'.split()),
 ('gto.qualification.sampling_policy','Policy'):set('q fallback native rules pi stats cache known ancestors lookup backoff _digest'.split()),
 ('gto.qualification.stream_policy','Policy'):set('q fallback native rules pi stats cache known ancestors lookup backoff _digest'.split()),
 ('gto.qualification.aligned_policy','Policy'):set('original base parent native rules stats policy_digest'.split()),
 ('gto.qualification.expanded_average','View'):set('original A'.split()),
 ('gto.qualification.nut_completion','Policy'):set('base config native rules policy_digest cache'.split()),
 ('gto.qualification.call_dominance','Policy'):set('base config native rules policy_digest'.split()),
 ('types','SimpleNamespace'):set('nodes keys lib splits visits R A initial_average initial_regret S base rows prior t P'.split()),
}
FROZEN_ATTRS=set('actual native rules stats policy_digest fallback pi lookup backoff'.split())
SOLVER_ATTRS=set('module rules iteration stats identity checkpoint_hash native'.split())

def allowed(module,name):
    if name=='Frozen' and module in ('frozen_release_controller','gto.qualification.batch_release'):return FROZEN_ATTRS
    return ATTRS.get((module,name))

def restore_object(module,name,state):
    attrs=allowed(module,name)
    if attrs is None or not set(state)<=attrs:raise ValueError('unapproved policy state')
    cls=getattr(importlib.import_module(module),name);obj=cls.__new__(cls);vars(obj).update(state);return obj

def restore_sparse(state,ctor,record):
    from gto.native.training import NativeGame
    from gto.qualification.native_mccfr import digest
    from gto.qualification.sparse_solver import Solver
    if not set(state)<=SOLVER_ATTRS:raise ValueError('unapproved Sparse state')
    obj=Solver.__new__(Solver);vars(obj).update(state)
    warm=dict(ctor['warm_data'],sharing=ctor['sharing'],extra_support=list(ctor['extra_support']))
    obj.core=obj.module.Sparse(NativeGame([100,100]),warm,ctor['seed'],ctor['full'],ctor['refined'],ctor['rows'],ctor['node_cap'])
    fd=_LOADER.raw_fd(record)
    try:obj.core.restore('/proc/self/fd/'+str(fd),digest(obj.identity))
    finally:os.close(fd)
    # All saved native rows/actions/R/A/prior/visits/master RNG must roundtrip,
    # not merely the finite response probes. Historical policy label stays separate.
    check=os.memfd_create('frozen-sparse-check',os.MFD_CLOEXEC)
    try:
        obj.core.save('/proc/self/fd/'+str(check),digest(obj.identity))
        if fd_sha(check)!=record['sha256']:raise ValueError('complete Sparse state differs')
    finally:os.close(check)
    return obj

def fd_sha(fd):
    os.lseek(fd,0,0);h=hashlib.sha256()
    while block:=os.read(fd,1048576):h.update(block)
    os.lseek(fd,0,0);return h.hexdigest()

@contextlib.contextmanager
def capture_sparse_constructors():
    """Capture actual model-only constructor inputs, returning originals unchanged."""
    from gto.qualification.sparse_solver import Solver
    original=Solver.__init__;signature=inspect.signature(original);records={}
    def wrapped(obj,*args,**kwargs):
        bound=signature.bind(obj,*args,**kwargs);bound.apply_defaults();original(obj,*args,**kwargs)
        records[id(obj)]={k:v for k,v in bound.arguments.items() if k not in ('self','module','origin')}
    Solver.__init__=wrapped
    try:yield records
    finally:Solver.__init__=original

def configure_lib(path,role):
    from gto.abstract import model
    from gto.qualification import fullstreet_solver as fs,stream_features
    if role=='features':
        lib=ctypes.CDLL(str(path));lib.stream_features.argtypes=[model.IP,model.IP,ctypes.c_int,ctypes.c_int,model.IP];lib.stream_features.restype=ctypes.c_int
        stream_features._lib=lib;return lib
    if role!='active':raise ValueError('unsupported runtime library')
    lib=fs.load(path);lib.active_eval.argtypes=[ctypes.c_int]*5+[model.IP]*15+[model.DP]*9+[ctypes.c_int,model.DP];lib.active_eval.restype=ctypes.c_int
    lib.active_rank.argtypes=[model.IP,ctypes.c_int];lib.active_rank.restype=ctypes.c_uint64
    lib.pcs_world.argtypes=[model.IP]*4;lib.pcs_world.restype=ctypes.c_int
    lib.pcs_terminal.argtypes=[ctypes.c_int]+[model.IP]*2+[model.DP]*3;lib.pcs_terminal.restype=ctypes.c_int
    return lib

class Writer(pickle.Pickler):
    def __init__(self,file,q,constructors,root,pins):
        super().__init__(file,protocol=4);self.q=q;self.constructors=constructors;self.root=root;self.pins=pins
        self.array_ids={};self.arrays=[];self.cores=[];self.extra_sources={};self.root_arrays={id(getattr(q,f)):f for f in FIELDS}
        self.runtime_paths={'active':Path(q.lib._name)}
    def persistent_id(self,obj):
        if obj is self.q:return ('selected-game',)
        if isinstance(obj,np.ndarray):
            if obj.dtype.hasobject:raise ValueError('object array prohibited')
            if id(obj) in self.root_arrays:return ('selected-array',self.root_arrays[id(obj)])
            if obj.nbytes>4096:
                if id(obj) not in self.array_ids:self.array_ids[id(obj)]=len(self.arrays);self.arrays.append(np.ascontiguousarray(obj))
                return ('array',self.array_ids[id(obj)])
        if isinstance(obj,ctypes.CDLL):
            digest=sha(Path(obj._name));role=next((r for r,h in self.pins['binaries'].items() if h==digest),None)
            if role not in ('active','features'):raise ValueError('unknown native library identity')
            return ('library',role)
        if isinstance(obj,types.ModuleType):
            if obj.__name__=='pokerid_rules':self.runtime_paths['rules']=Path(obj.__file__);return ('module','pokerid_rules')
            names={'_qualification_native':'native','_sparse_qualification':'sparse'}
            role=names.get(obj.__name__)
            if role is None or sha(Path(obj.__file__))!=self.pins['binaries'][role]:raise ValueError('unapproved runtime module')
            self.runtime_paths[role]=Path(obj.__file__)
            return ('module',role)
        return None
    def reducer_override(self,obj):
        from gto.qualification.sparse_solver import Solver
        if type(obj) is Solver:
            if id(obj) not in self.constructors:raise ValueError('missing actual frozen Sparse constructor inputs')
            state={k:v for k,v in vars(obj).items() if k!='core'}
            if not set(state)<=SOLVER_ATTRS:raise ValueError('Sparse attributes outside model whitelist')
            fd=os.memfd_create('snapshot-frozen-core',os.MFD_CLOEXEC)
            from gto.qualification.native_mccfr import digest
            obj.core.save('/proc/self/fd/'+str(fd),digest(obj.identity))
            size=os.fstat(fd).st_size
            if size>256*1024**2:raise ValueError('frozen core RAM cap')
            record=dict(index=len(self.cores),raw_bytes=size,sha256=fd_sha(fd));self.cores.append((fd,record))
            return restore_sparse,(state,self.constructors[id(obj)],record)
        kind=(type(obj).__module__,type(obj).__name__);attrs=allowed(*kind)
        if attrs is not None:
            state=vars(obj).copy()
            if not set(state)<=attrs:raise ValueError('unknown model attributes '+str((kind,sorted(set(state)-attrs))))
            if kind[0]=='frozen_release_controller':
                path=Path(type(obj).__init__.__code__.co_filename)
                if not path.resolve().is_relative_to(self.root.resolve()):raise ValueError('controller outside protected source root')
                self.extra_sources['sources/frozen_release_controller.py']=path
            return restore_object,(*kind,state)
        if isinstance(obj,(np.ndarray,np.dtype,np.generic,types.FunctionType,type)):
            # Globals are separately restricted on read; never dump module state.
            return NotImplemented
        if type(obj).__module__ in ('builtins','collections'):return NotImplemented
        raise ValueError('unapproved object in frozen policy '+str(kind))

class RestrictedReader(pickle.Unpickler):
    def __init__(self,file,loader):super().__init__(file);self.loader=loader
    def persistent_load(self,pid):
        if pid==('selected-game',):return self.loader.q
        if pid[0]=='selected-array' and pid[1] in FIELDS:return getattr(self.loader.q,pid[1])
        if pid[0]=='array':return self.loader.array(pid[1])
        if pid[0]=='library':return self.loader.library(pid[1])
        if pid[0]=='module':return self.loader.module(pid[1])
        raise ValueError('unknown persistent reference')
    def find_class(self,module,name):
        safe={('gto.qualification.frozen_snapshot','restore_object'),('gto.qualification.frozen_snapshot','restore_sparse'),
              ('numpy._core.multiarray','_reconstruct'),('numpy._core.multiarray','scalar'),('numpy','ndarray'),('numpy','dtype'),
              ('collections','Counter'),('collections','OrderedDict'),('builtins','set'),('builtins','frozenset')}
        if (module,name) not in safe:raise ValueError('pickle global prohibited '+str((module,name)))
        return super().find_class(module,name)

def graph_dump(q,graph,constructors,root,pins):
    """Compress pickle directly into bounded RAM; no huge raw pickle file."""
    fd=os.memfd_create('frozen-graph-zstd',os.MFD_CLOEXEC);p=subprocess.Popen(['zstd','-q','-6','-c'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    errors=[]
    def drain():
        n=0
        try:
            while chunk:=p.stdout.read(65536):
                n+=len(chunk)
                if n>MAX_GRAPH:raise MemoryError('compressed graph stream cap')
                write_all(fd,chunk)
        except BaseException as error:errors.append(error);p.kill()
    thread=threading.Thread(target=drain);thread.start();writer=Writer(p.stdin,q,constructors,root,pins)
    try:writer.dump(graph);p.stdin.close();thread.join();status=p.wait()
    except BaseException:
        if p.poll() is None:p.kill()
        p.wait();thread.join()
        if errors:raise errors[0]
        raise
    finally:p.stdout.close()
    if status or errors:raise ValueError('frozen graph compression failed')
    os.lseek(fd,0,0);return writer,fd

def export(q,graph,rng,constructors,output,*,root,pins,cap=512*1024**2):
    writer,graphfd=graph_dump(q,graph,constructors,root,pins);numericfd=os.memfd_create('selected-numeric-tar',os.MFD_CLOEXEC)
    source={('sources/'+p.relative_to(root).as_posix()):p for p in (root/'gto').rglob('*') if p.is_file() and p.suffix in ('.py','.cc','.h')}
    source.update(writer.extra_sources)
    # Real frozen providers deliberately retain rules=None; still include the
    # exact public rules source beside their actual pinned native module.
    writer.runtime_paths.setdefault('rules',writer.runtime_paths['native'].parent/'pokerid_rules.py')
    source['sources/pokerid_rules.py']=writer.runtime_paths['rules']
    for name in ('g11_native_state.h','g11_rules_embed.h','replay.cc','build.json'):
        source['sources/native-build/'+name]=writer.runtime_paths['native'].parent/name
    source['sources/gto/qualification/snapshot_build_pins.json']=root/'gto/qualification/snapshot_build_pins.json'
    identity=dict(sources={name:sha(path) for name,path in source.items()},binary_sha256=pins['binaries']['active'])
    with os.fdopen(os.dup(numericfd),'wb') as f:numeric.archive(q,f,identity,rng,max_bytes=cap)
    binaries=dict(writer.runtime_paths,features=Path(__import__('gto.qualification.stream_features',fromlist=['build']).build()._name));binaries.pop('rules')
    for role,path in binaries.items():
        if sha(path)!=pins['binaries'][role]:raise ValueError('actual runtime build pin')
    manifest=dict(schema='frozen-policy-independent-v1',files={},arrays=[],cores=[],binaries={},root_S=q.S,root_t=q.t,
                  selected_SHA={f:streamed.array_sha(getattr(q,f)) for f in FIELDS},includes_frozen_graph=True,
                  independent_restore_verified=False,payload_scope='model/source/build only; no credentials/environment/Git/DB')
    class Guard:
        def __init__(self):self.n=0;self.h=hashlib.sha256()
        def write(self,data):
            if self.n+len(data)>cap:raise OSError(28,'owner-approved snapshot byte cap')
            n=output.write(data)
            if n!=len(data):raise OSError('short archive write')
            self.n+=n;self.h.update(data);return n
    guard=Guard()
    try:
        with tarfile.open(fileobj=guard,mode='w|') as tar:
            def add(name,file,size,digest):
                if size>MAX_MEMBER and name!='numeric.tar':raise ValueError('bounded archive member')
                info=tarfile.TarInfo(name);info.size=size;info.mode=0o600;tar.addfile(info,file)
                manifest['files'][name]=dict(bytes=size,sha256=digest)
            def raw(name,data):add(name,io.BytesIO(data),len(data),hashlib.sha256(data).hexdigest())
            def add_fd(name,fd):
                digest=fd_sha(fd)
                with os.fdopen(os.dup(fd),'rb') as f:add(name,f,os.fstat(fd).st_size,digest)
            add_fd('numeric.tar',numericfd)
            manifest['graph_parts']=[];os.lseek(graphfd,0,0)
            while block:=os.read(graphfd,1048576):
                name='graph/part-'+str(len(manifest['graph_parts']))+'.zstpart';raw(name,block);manifest['graph_parts'].append(name)
            for name,path in sorted(source.items()):
                with path.open('rb') as f:add(name,f,path.stat().st_size,sha(path))
            for role,path in binaries.items():
                name='binaries/'+role+path.suffix;manifest['binaries'][role]=name
                with path.open('rb') as f:add(name,f,path.stat().st_size,sha(path))
            def parts(label,chunks):
                records=[]
                for j,block in enumerate(chunks):
                    encoded=subprocess.check_output(['zstd','-q','-1','-c'],input=block);name=f'data/{label}-{j}.zst';raw(name,encoded)
                    records.append(dict(path=name,raw_bytes=len(block)))
                return records
            for j,array in enumerate(writer.arrays):
                manifest['arrays'].append(dict(dtype=array.dtype.str,shape=list(array.shape),sha256=streamed.array_sha(array.ravel()),
                    parts=parts('array-'+str(j),numeric.chunks(array.ravel()))))
            for fd,record in writer.cores:
                os.lseek(fd,0,0)
                record['parts']=parts('core-'+str(record['index']),iter(lambda:os.read(fd,1048576),b''));manifest['cores'].append(record)
            # Descriptor held in pickle predates parts; reader resolves it by index.
            raw_manifest=json.dumps(manifest,sort_keys=True,separators=(',',':')).encode();info=tarfile.TarInfo('manifest.json');info.size=len(raw_manifest);info.mode=0o600;tar.addfile(info,io.BytesIO(raw_manifest))
        return dict(bytes=guard.n,sha256=guard.h.hexdigest(),manifest=manifest,numeric_only=False)
    finally:
        os.close(graphfd);os.close(numericfd)
        for fd,_ in writer.cores:os.close(fd)

def extract(archive,folder,expected_sha):
    """Verify whole bytes before any code load; stream nested numeric shards."""
    folder=Path(folder)
    if folder.exists():raise FileExistsError('fresh isolated restore directory')
    if fd_sha(archive.fileno())!=expected_sha:raise ValueError('downloaded archive SHA')
    folder.mkdir();observed={}
    def member(info,stream,destination):
        path=Path(info.name)
        if not info.isfile() or path.is_absolute() or '..' in path.parts or info.size>MAX_MEMBER:raise ValueError('unsafe archive member')
        out=destination/path;out.parent.mkdir(parents=True,exist_ok=True);h=hashlib.sha256();n=0
        with out.open('xb') as f:
            while block:=stream.read(65536):f.write(block);h.update(block);n+=len(block)
        if n!=info.size:raise ValueError('member length')
        return dict(bytes=n,sha256=h.hexdigest())
    with tarfile.open(fileobj=archive,mode='r|') as tar:
        for info in tar:
            stream=tar.extractfile(info)
            if info.name=='numeric.tar':
                # Hash nested bytes while tar consumes them, without staging it.
                class Hashing:
                    def __init__(self):self.h=hashlib.sha256();self.n=0
                    def read(self,n=-1):
                        b=stream.read(n);self.h.update(b);self.n+=len(b);return b
                reader=Hashing()
                with tarfile.open(fileobj=reader,mode='r|') as inner:
                    for item in inner:member(item,inner.extractfile(item),folder/'numeric')
                while reader.read(65536):pass
                observed[info.name]=dict(bytes=reader.n,sha256=reader.h.hexdigest())
            else:observed[info.name]=member(info,stream,folder)
    manifest=json.loads((folder/'manifest.json').read_text());observed.pop('manifest.json')
    if observed!=manifest['files']:raise ValueError('archive member manifest mismatch')
    return manifest

class Loader:
    def __init__(self,folder,manifest):self.folder=Path(folder);self.manifest=manifest;self.libs={};self.modules={};self.arrays={};self.q=None
    def library(self,role):
        if role not in self.libs:self.libs[role]=configure_lib(self.folder/self.manifest['binaries'][role],role)
        return self.libs[role]
    def module(self,role):
        if role in self.modules:return self.modules[role]
        name={'native':'_qualification_native','sparse':'_sparse_qualification','pokerid_rules':'pokerid_rules'}[role]
        path=self.folder/('sources/pokerid_rules.py' if role=='pokerid_rules' else self.manifest['binaries'][role])
        spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);self.modules[role]=module;return module
    def raw_fd(self,record):
        record=self.manifest['cores'][record['index']];fd=os.memfd_create('frozen-core-readback',os.MFD_CLOEXEC);h=hashlib.sha256();n=0
        for part in record['parts']:
            raw=subprocess.check_output(['zstd','-d','-q','-c',str(self.folder/part['path'])])
            if len(raw)!=part['raw_bytes'] or len(raw)>1048576:raise ValueError('bounded core shard')
            write_all(fd,raw);h.update(raw);n+=len(raw)
        if n!=record['raw_bytes'] or h.hexdigest()!=record['sha256']:raise ValueError('core content SHA')
        os.lseek(fd,0,0);return fd
    def array(self,index):
        if type(index) is not int or not 0<=index<len(self.manifest['arrays']):raise ValueError('array reference')
        if index not in self.arrays:
            record=self.manifest['arrays'][index];dtype=np.dtype(record['dtype'])
            if dtype.hasobject:raise ValueError('object array prohibited')
            out=np.empty(record['shape'],dtype=dtype);data=out.ravel().view(np.uint8);at=0
            for part in record['parts']:
                raw=subprocess.check_output(['zstd','-d','-q','-c',str(self.folder/part['path'])])
                if len(raw)!=part['raw_bytes'] or len(raw)>1048576 or at+len(raw)>len(data):raise ValueError('bounded array shard')
                data[at:at+len(raw)]=np.frombuffer(raw,dtype=np.uint8);at+=len(raw)
            if at!=len(data) or streamed.array_sha(out.ravel())!=record['sha256']:raise ValueError('frozen array SHA')
            self.arrays[index]=out
        return self.arrays[index]
    def restore(self):
        global _LOADER
        self.library('features');self.q,meta,rng=numeric.restore(self.folder/'numeric',self.library('active'))
        if {f:streamed.array_sha(getattr(self.q,f)) for f in FIELDS}!=self.manifest['selected_SHA']:raise ValueError('selected arrays')
        p=subprocess.Popen(['zstd','-d','-q','-c'],stdin=subprocess.PIPE,stdout=subprocess.PIPE);errors=[]
        def feed():
            try:
                for name in self.manifest['graph_parts']:
                    with (self.folder/name).open('rb') as inp:
                        while block:=inp.read(65536):p.stdin.write(block)
            except BaseException as error:errors.append(error)
            finally:p.stdin.close()
        feeder=threading.Thread(target=feed);feeder.start()
        _LOADER=self
        try:
            graph=RestrictedReader(p.stdout,self).load()
            if p.stdout.read(1) or p.wait():raise ValueError('frozen graph trailing/truncated')
            feeder.join()
            if errors:raise ValueError('frozen graph input failed')
        finally:
            _LOADER=None
            if p.poll() is None:p.kill();p.wait()
            p.stdout.close();feeder.join()
        for name,array in graph['selected_aux'].items():setattr(self.q,name,array)
        return self.q,graph,rng
