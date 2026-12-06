"""Free isolated runner feasibility: reproduce actual pinned builds, never fake SHA.

No checkpoint transfer or training. Only a matching build may be used by later
snapshot materialization. Sources and all original recipes stay unchanged.
"""
import json,os,platform,shutil,subprocess,sys,sysconfig,time
from pathlib import Path
from gto.qualification.policy import sha

def run():
    pin=json.loads(Path(__file__).with_name('snapshot_build_pins.json').read_text())
    actual_compiler=subprocess.check_output(['c++','--version'],text=True).splitlines()[0]
    if sys.version.split()[0]!=pin['python'] or actual_compiler!=pin['compiler']:
        raise RuntimeError('pinned Python/compiler unavailable; do not replace protected build identity')
    for path,digest in pin['sources'].items():
        if sha(Path(path))!=digest:raise RuntimeError('pinned source changed '+path)
    # Preserve the compiler-visible public SDK path used by the original build.
    # This is a symlink to this image's own CPython headers, not copied secrets.
    sdk=Path(pin['python_include']);current=Path(sysconfig.get_path('include'))
    if not sdk.exists():sdk.parent.mkdir(parents=True,exist_ok=True);sdk.symlink_to(current,target_is_directory=True)
    if not sdk.samefile(current):raise RuntimeError('unexpected existing SDK path; no overwrite')
    if shutil.disk_usage('.').free<2*1024**3:raise RuntimeError('preflight needs 2GiB real free runner disk')
    from gto.qualification import active_chance as ac,stream_features as features,build as native,sparse_solver as sparse
    start=time.monotonic();a=ac.build('/tmp/approved-active-build');f=features.build()
    # Existing native builder produces the same pinned sources and wheel. Before
    # loading its result, compile with the original explicit SDK include path.
    root=Path('/tmp/native-qualification')
    if root.exists():raise RuntimeError('fresh isolated native build directory required')
    out=native.build(root);info=json.loads((root/'build.json').read_text());cmd=info['command']
    cmd=[('-I'+str(sdk)) if x=='-I'+str(current) else x for x in cmd]
    subprocess.run(cmd,check=True)
    info.update(command=cmd,native_binary_sha256=sha(out),sdk_path_reproduced=True)
    (root/'build.json').write_text(json.dumps(info,indent=2)+'\n')
    target=Path('/tmp/sparse');target.mkdir();so=target/('_sparse_qualification'+sysconfig.get_config_var('EXT_SUFFIX'))
    command=['c++','-O3','-std=c++20','-fno-fast-math','-ffp-contract=off','-shared','-fPIC',
             str(Path(sparse.__file__).with_name('sparse_native.cc')),'-I'+str(root),
             '-I'+str(root/'headers/pybind11/include'),'-I'+str(sdk),'-o',str(so)]
    subprocess.run(command,check=True)
    hashes={'active':sha(Path(a._name)),'features':sha(Path(f._name)),'native':sha(out),'sparse':sha(so)}
    report=dict(compiler=actual_compiler,python=sys.version.split()[0],platform=platform.machine(),actual_binaries=hashes,
        expected_binaries=pin['binaries'],all_builds_exact=hashes==pin['binaries'],source_pins_exact=True,
        wall_seconds=time.monotonic()-start,free_disk_bytes=shutil.disk_usage('.').free,
        memory_total_bytes=int(os.sysconf('SC_PHYS_PAGES'))*os.sysconf('SC_PAGE_SIZE'),
        snapshot_saved=False,learning_updates=0)
    print('SNAPSHOT_BUILD_PREFLIGHT='+json.dumps(report,sort_keys=True),flush=True)
    if not report['all_builds_exact']:raise RuntimeError('reproducible build gate failed; originals unchanged, no archive claim')
    return report

if __name__=='__main__':run()
