#!/usr/bin/env python3
"""Pinned manual Ares SF build, no workflows or global installs."""
import argparse, datetime, hashlib, json, os, pathlib, platform, re, shutil, subprocess, sys, tarfile, traceback, zipfile
P=pathlib.Path
ROOT=P(__file__).resolve().parent
SF='35ce4c247a6a69bf1d04d48e264b8f9a396eaa0d'
UP='0b928930af4cc59ed99e942996f0d3c815379388'
ROM_SHA='b73f972bdf35b577cd4bb3979655f9d59f24d7d2558d8e0b0560bc1ab7fc41a4'
ROM=ROOT/'rom'/'Silicon-Synapse-Rumble-Probe.bin'
HEADER_PATCH=ROOT/'0016-md-synapse-windows-headers.patch'
HEADER_PATH='ares/md/controller/controller.cpp'
ISOLATION_PATCH=ROOT/'0017-md-synapse-isolate-xinput.patch'

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def run(cmd,cwd=None,env=None,check=True,capture=False):
    cmd=[x.as_posix() if isinstance(x,P) and os.name=='nt' else str(x) for x in cmd]
    if os.name=='nt' and cmd[0] in ('git','cmake','ninja','clang','clang++','llvm-objdump'):
        cmd[0]=str(portable_tool(cmd[0]))
    print('\n> '+subprocess.list2cmdline(cmd),flush=True)
    with LOG.open('a',encoding='utf-8') as f:
        f.write('\n> '+subprocess.list2cmdline(cmd)+'\n');f.flush()
        proc=subprocess.Popen(cmd,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace',bufsize=1)
        lines=[]
        for l in proc.stdout:
            f.write(l);f.flush();print(l,end='',flush=True)
            if capture:lines.append(l)
        proc.stdout.close()
        rc=proc.wait();f.write(f'\n[exit {rc}]\n')
    if check and rc:raise RuntimeError(f'exit {rc}: {cmd[0]} {cmd[1:3]}')
    return (rc,''.join(lines)) if capture else rc

def git(d,*args,**kw):return run(['git','-C',d,*args],**kw)
def out(d,*args):return git(d,*args,capture=True)[1].strip()

def checkout(d,url,revision,branch=None):
    d.mkdir(parents=True,exist_ok=True)
    if not (d/'.git').is_dir():
        if any(d.iterdir()):raise RuntimeError(f'Not an empty Git directory: {d}')
        git(d,'init','-q');git(d,'config','core.autocrlf','false');git(d,'remote','add','origin',url)
    if out(d,'remote','get-url','origin')!=url:raise RuntimeError(f'Unexpected origin in {d}')
    rc,_=git(d,'rev-parse','--verify','HEAD',check=False,capture=True)
    if rc:
        if git(d,'fetch','--depth=1','origin',revision,check=False):
            if not branch:raise RuntimeError('Cannot fetch pinned upstream revision')
            git(d,'fetch','--depth=1','origin',branch)
            if out(d,'rev-parse','FETCH_HEAD')!=revision:raise RuntimeError('Branch moved; refusing wrong revision')
        git(d,'checkout','--detach',revision)
    if out(d,'rev-parse','HEAD')!=revision:raise RuntimeError(f'Wrong revision at {d}; use --fresh')

class PatchStateError(RuntimeError):
    pass

def fix_windows_header_order(src,marker,state):
    """Upgrade FIX5/6 in place; retain staged manifest and Ninja outputs."""
    patches=[('header_fix',HEADER_PATCH),('isolation_fix',ISOLATION_PATCH)]
    for key,patch in patches:
        if not patch.is_file():raise RuntimeError(f'Missing patch: {patch.name}')
        digest=sha(patch)
        previous=state.get(key)
        if previous is not None:
            if previous!=digest:raise PatchStateError(f'Unexpected {key} digest')
            # 0017 supersedes 0016, so only reverse-check the last applied patch.
            if key=='header_fix' and state.get('isolation_fix'):continue
            if git(src,'apply','--reverse','--check','--index',patch,check=False):
                raise PatchStateError(f'Recorded patch absent: {patch.name}')
            continue
        if key=='header_fix' and state.get('isolation_fix'):raise PatchStateError('Invalid patch sequence')
        git(src,'apply','--check','--index',patch)
        git(src,'apply','--index',patch)
        state[key]=digest
        state['tree']=out(src,'write-tree')
        tmp=marker.with_suffix('.tmp')
        tmp.write_text(json.dumps(state,indent=2))
        os.replace(tmp,marker)
    print('FIX7: XInput isolated from core; existing build tree retained.',flush=True)

def patch_sources(src,sf,linux):
    patches=sorted((sf/'patches').glob('*.patch'))
    if linux:patches+=sorted((sf/'patches'/'linux').glob('*.patch'))
    if not any(x.name=='0015-md-synapse-db9-rumble.patch' for x in patches):raise RuntimeError('Synapse patch missing')
    marker=src.parent/('patch-state.json' if src.name=='ares' else src.name+'-patch-state.json')
    expected={x.relative_to(sf).as_posix():sha(x) for x in patches}
    if marker.exists():
        try:
            state=json.loads(marker.read_text())
            previous={k.replace('\\','/'):v for k,v in state['patches'].items()}
            if previous!=expected:raise PatchStateError('Patch manifest differs from pinned patches')
            if state['tree']!=out(src,'write-tree'):raise PatchStateError('Staged Git tree differs from marker')
            if git(src,'diff','--quiet',check=False):raise PatchStateError('Unstaged source changes')
        except (ValueError,KeyError,TypeError,AttributeError) as e:
            raise PatchStateError('Invalid patch state marker') from e
        fix_windows_header_order(src,marker,state)
        return
    if git(src,'diff','--quiet',check=False) or git(src,'diff','--cached','--quiet',check=False):raise PatchStateError('Partial or modified checkout')
    for patch in patches:
        git(src,'apply','--check','--index','--whitespace=nowarn',patch)
        git(src,'apply','--index','--whitespace=nowarn',patch)
    state={'patches':expected,'tree':out(src,'write-tree')}
    marker.write_text(json.dumps(state,indent=2))
    fix_windows_header_order(src,marker,state)

def recover_sources(src,sf,linux):
    """Reuse local Git objects, never delete or reset the user's original checkout."""
    # Prefer a previously recovered checkout if present and fully valid.
    recovered=src.parent/'ares-recovered'
    if recovered.exists():
        try:
            checkout(recovered,'https://github.com/ares-emulator/ares.git',UP)
            patch_sources(recovered,sf,linux)
            return recovered
        except (PatchStateError,RuntimeError):
            recovered=src.parent/('ares-recovered-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    else:
        try:
            patch_sources(src,sf,linux)
            return src
        except PatchStateError as e:
            print(f'Cached patch state cannot be reused: {e}. Rebuilding from local Git objects; old sources preserved.',flush=True)
    # HEAD and remote of src were already verified. Clone only the committed data,
    # not the old working tree or index, and disable hardlinks for independent copies.
    run(['git','clone','--local','--no-hardlinks','--no-checkout',src,recovered])
    git(recovered,'remote','set-url','origin','https://github.com/ares-emulator/ares.git')
    git(recovered,'config','core.autocrlf','false')
    git(recovered,'checkout','--detach',UP)
    checkout(recovered,'https://github.com/ares-emulator/ares.git',UP)
    patch_sources(recovered,sf,linux)
    print(f'Recovered pinned sources: {recovered}',flush=True)
    return recovered

def copy_rundir(src,dst):
    if dst.exists():raise RuntimeError(f'Output already exists: {dst}')
    shutil.copytree(src,dst,symlinks=(os.name!='nt'))

def portable_tool(name):
    root=P(os.environ['SSYN_PORTABLE_ROOT']).resolve()
    candidate=shutil.which(name)
    if not candidate or not P(candidate).resolve().is_relative_to(root):
        raise RuntimeError(f'Non-local or missing tool: {name}: {candidate}')
    return P(candidate)

def windows_preflight(base):
    for name in ('git','cmake','ninja','clang','clang++','llvm-objdump'):
        p=portable_tool(name);run([p,'--version'])
    project=base/'portable-preflight';project.mkdir(exist_ok=True)
    (project/'CMakeLists.txt').write_text('cmake_minimum_required(VERSION 3.28)\nproject(SSYNPreflight LANGUAGES C CXX)\nset(CMAKE_CXX_STANDARD 20)\nadd_executable(probe probe.cpp)\n')
    (project/'probe.cpp').write_text('#include <windows.h>\n#include <xinput.h>\n#include <thread>\n#include <span>\nint main(){ XINPUT_VIBRATION v{}; int a[2]={1,2}; std::span<int> s(a); std::thread t([]{}); t.join(); return v.wLeftMotorSpeed || s.size()!=2; }\n')
    opts=[f'-DCMAKE_C_COMPILER={portable_tool("clang").as_posix()}',f'-DCMAKE_CXX_COMPILER={portable_tool("clang++").as_posix()}',f'-DCMAKE_MAKE_PROGRAM={portable_tool("ninja").as_posix()}']
    run(['cmake','-S',project,'-B',project/'build','-G','Ninja',*opts]);run(['cmake','--build',project/'build']);run([project/'build'/'probe.exe'])
    return opts

def copy_windows_runtime(dest):
    # Resolve Windows directories by native API (MSYS may remove SystemRoot).
    sys.path.insert(0, str(ROOT))
    from runtime_windows import windows_dirs, clean_env, collect_dlls, run_capture
    win,system=windows_dirs()
    root=P(os.environ['SSYN_PORTABLE_ROOT'])/'clang64'/'bin'
    def inspect(pe):
        return run([portable_tool('llvm-objdump'),'-p',pe],capture=True)[1]
    report=collect_dlls(dest,root,system,inspect)
    (dest/'imports.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    env=clean_env(win,system,ROOT/'tools-portable'/'runtime-home')
    rc,raw=run_capture([dest/'ares.exe','--version'],dest,env,dest/'startup.log',timeout=30)
    if rc:raise RuntimeError(f'Executable startup failed, exit {rc}; see startup.log')

def package(dest,kind,sf,meta):
    shutil.copy2(ROM,dest/ROM.name)
    shutil.copy2(ROOT/'smoke_linux.py',dest/'smoke_linux.py')
    shutil.copy2(ROOT/'START_RUMBLE.bat',dest/'START_RUMBLE.bat')
    shutil.copy2(ROOT/'START_TRACE.bat',dest/'START_TRACE.bat')
    shutil.copy2(ROOT/'rom'/'build_rumble_rom.py',dest/'build_rumble_rom.py')
    if (sf/'tools'/'aressf.py').exists():shutil.copy2(sf/'tools'/'aressf.py',dest/'aressf.py')
    if kind=='linux':
        exe=dest/'bin'/'ares'
        if not exe.is_file():raise RuntimeError(f'Missing expected ELF: {exe}')
        rc,ldd=run(['ldd',exe],check=False,capture=True)
        (dest/'ldd.txt').write_text(ldd)
        # Include the non-glibc runtime dependencies as a fallback for the receiving lab.
        # Leave the host dynamic loader and glibc family alone.
        runtime=dest/'runtime-libs';runtime.mkdir(exist_ok=True)
        skip={'libc.so.6','libm.so.6','libpthread.so.0','libdl.so.2','librt.so.1','libresolv.so.2','libutil.so.1','libanl.so.1','libmvec.so.1','ld-linux-x86-64.so.2'}
        for name,source in re.findall(r'^\s*(\S+)\s+=>\s+(/\S+)\s+\(',ldd,re.M):
            if name in skip or not P(source).is_file():continue
            shutil.copy2(P(source).resolve(),runtime/name)
        (runtime/'README.txt').write_text('Fallback only: use host libraries first. If needed, prepend this directory to LD_LIBRARY_PATH. Glibc/loader intentionally not bundled.\n')
        meta['ldd_exit']=rc
    else:
        found=list(dest.rglob('ares.exe'))
        if len(found)!=1:raise RuntimeError(f'Expected one ares.exe, found {found}')
        exe=found[0]
        if exe.parent!=dest:raise RuntimeError(f'Unexpected Windows rundir layout: {exe}')
    meta.update(executable=str(exe.relative_to(dest)),executable_sha256=sha(exe),rom_sha256=sha(ROM))
    (dest/'manifest.json').write_text(json.dumps(meta,indent=2))
    shutil.copy2(LOG,dest/'build.log')
    if kind=='linux':
        archive=ROOT/'ENVIAR_ARES_LINUX_PARA_BRODINHA.tar.gz'
        temp=archive.with_suffix('.tmp')
        with tarfile.open(temp,'w:gz',compresslevel=3) as t:t.add(dest,arcname='ares_sf_linux')
    else:
        archive=ROOT/'ARES_SF_WINDOWS.zip';temp=archive.with_suffix('.tmp')
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for f in dest.rglob('*'):
                if f.is_file():z.write(f,P('ares_sf_windows')/f.relative_to(dest))
    os.replace(temp,archive)
    print(f'\nBUILD ARTIFACT: {archive}\nSHA256: {sha(archive)}',flush=True)
    return archive

def main():
    global LOG
    a=argparse.ArgumentParser();a.add_argument('kind',choices=['windows','linux']);a.add_argument('--fresh',action='store_true');a.add_argument('--cores',default=None);a.add_argument('--jobs',type=int,default=8);args=a.parse_args()
    kind=args.kind
    if (kind=='windows')!=(os.name=='nt'):raise SystemExit('Use Windows Python for windows, Linux Python/WSL for linux')
    logs=ROOT/'logs';logs.mkdir(exist_ok=True)
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');LOG=logs/f'{kind}-{stamp}.log';LOG.touch()
    base=ROOT/'work' if kind=='windows' else P.home()/'.silicon-ares-build'/hashlib.sha256(str(ROOT).encode()).hexdigest()[:12]
    base=base/(f'{kind}-{stamp}' if args.fresh else kind);base.mkdir(parents=True,exist_ok=True)
    try:
        print('SSYN-007B incremental XInput isolation FIX7',flush=True)
        with LOG.open('a',encoding='utf-8') as f:f.write('SSYN-007B incremental XInput isolation FIX7\n')
        if sha(ROM)!=ROM_SHA:raise RuntimeError('ROM SHA256 mismatch')
        if kind=='windows':
            if not os.environ.get('SSYN_PORTABLE_ROOT') or sys.prefix==sys.base_prefix:raise RuntimeError('Run BUILD_WINDOWS.bat; isolated toolchain and venv required')
            win_opts=windows_preflight(base)
        elif os.environ.get('SSYN_PRIVATE_WSL')!='1' or sys.prefix==sys.base_prefix:
            raise RuntimeError('Use isolated WSL launcher; host tools are not allowed')
        for tool in ['git','cmake']+(['ninja','c++','pkg-config','ldd'] if kind=='linux' else []):
            if not shutil.which(tool):raise RuntimeError(f'Missing prerequisite: {tool}')
        if args.jobs<1:raise RuntimeError('jobs must be positive')
        run(['cmake','--version']);run(['git','--version'])
        if kind=='linux':
            run(['pkg-config','--modversion','gtk+-3.0'])
            run(['c++','--version'])
        sf=base/'ares_sf';src=base/'ares'
        checkout(sf,'https://github.com/llioncourt/ares_sf.git',SF,'synapse-rumble')
        if (sf/'ARES_COMMIT').read_text().strip()!=UP:raise RuntimeError('Upstream pin mismatch')
        if sha(sf/'tools'/'synapse'/ROM.name)!=ROM_SHA:raise RuntimeError('Published ROM mismatch')
        checkout(src,'https://github.com/ares-emulator/ares.git',UP)
        if git(sf,'diff','--quiet','HEAD','--','patches',check=False):raise RuntimeError('Pinned ares_sf patch files have local changes; refusing to build')
        if out(sf,'ls-files','--others','--exclude-standard','--','patches'):raise RuntimeError('Unexpected untracked patch files; refusing to build')
        src=recover_sources(src,sf,kind=='linux')
        cores=args.cores or 'md'
        options=['-UARES_CORES'] if cores=='all' else [f'-DARES_CORES={cores}']
        if kind=='windows':
            build=base/('cmake-portable' if src.name=='ares' else 'cmake-portable-'+src.name)
            # Compile real patched host header and protocol unit test with local Clang/MinGW first.
            inc=src/'ares/md/controller/sf-synapse';test=base/'synapse-test.exe'
            run(['clang++','-std=c++20','-Wall','-Wextra','-Werror','-I',inc,sf/'tools/synapse/test.cpp','-o',test]);run([test])
            probe=base/'host-probe.cpp';probe.write_text('#include "host.hpp"\nint main(){ return 0; }\n')
            run(['clang++','-std=c++20','-DNOMINMAX','-I',inc,probe,inc/'xinput.cpp','-o',base/'host-probe.exe']);run([base/'host-probe.exe'])
            run(['cmake','-S',src,'-B',build,'-G','Ninja',*win_opts,'-DCMAKE_BUILD_TYPE=Release','-DARES_BUILD_LOCAL=OFF','-DENABLE_IPO=OFF','-DENABLE_CCACHE=OFF','-DARES_BUILD_OPTIONAL_TARGETS=OFF','-DARES_ENABLE_LIBRASHADER=OFF',*options])
            # Compile the exact failed translation unit first, with Ares headers and actual SDK.
            run(['ninja','-C',build,'ares/CMakeFiles/ares.dir/md/controller/sf-synapse/xinput.cpp.obj','ares/CMakeFiles/ares.dir/md/controller/controller.cpp.obj'])
            run(['cmake','--build',build,'--target','desktop-ui','--parallel',args.jobs]);rd=build/'desktop-ui'/'rundir'
        else:
            build=base/('cmake' if src.name=='ares' else 'cmake-'+src.name)
            run(['cmake','-S',src,'-B',build,'-G','Ninja','-DARES_BUILD_LOCAL=OFF','-DCMAKE_BUILD_TYPE=Release','-DARES_ENABLE_SDL=OFF','-DENABLE_IPO=OFF','-DENABLE_CCACHE=OFF',*options])
            run(['cmake','--build',build,'--target','desktop-ui','--parallel',args.jobs]);rd=build/'rundir'
            # Exercise the exact patched header, not a copy from another checkpoint.
            test=base/'synapse-test'
            run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-I',src/'ares/md/controller/sf-synapse',sf/'tools/synapse/test.cpp','-o',test]);run([test])
        dest=base/f'package-{stamp}';copy_rundir(rd,dest)
        meta={'ares_sf_commit':SF,'ares_commit':UP,'patched_git_tree':out(src,'write-tree'),'local_header_fix_sha256':sha(HEADER_PATCH),'local_isolation_fix_sha256':sha(ISOLATION_PATCH),'platform':platform.platform(),'machine':platform.machine(),'cores':cores,'build':'success','runtime_test':'not run','build_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
        if kind=='windows':
            copy_windows_runtime(dest)
            meta['runtime_test']='--version startup exit 0; no physical rumble'
        if kind=='linux':
            shutil.copy2(ROM,dest/ROM.name)
            rc=run([sys.executable,ROOT/'smoke_linux.py',dest],check=False)
            meta['runtime_test']='trace smoke exit '+str(rc)+' (see smoke logs/screenshots; no physical rumble)'
        package(dest,kind,sf,meta)
        return 0
    except Exception:
        msg=traceback.format_exc();print(msg,flush=True)
        with LOG.open('a') as f:f.write(msg)
        archive=ROOT/f'ENVIAR_ARES_{kind.upper()}_ERRO_PARA_BRODINHA.zip'
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:z.write(LOG,LOG.name)
        print('SEND ERROR LOG:',archive,flush=True);return 1

if __name__=='__main__':sys.exit(main())
