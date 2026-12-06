#!/usr/bin/env python3
"""Recover FIX7's already linked ares executable. No compiler, Git, downloads or installer."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback
import zipfile
sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime_windows import windows_dirs, clean_env, collect_dlls, run_capture

ROOT=Path(__file__).resolve().parent
ROM='Silicon-Synapse-Rumble-Probe.bin'
ROM_SHA='b73f972bdf35b577cd4bb3979655f9d59f24d7d2558d8e0b0560bc1ab7fc41a4'
FIX7='5c83d9a3bd1f3eeedaa3267b96e599df96160987'
UP='0b928930af4cc59ed99e942996f0d3c815379388'


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def build_evidence(log):
    text=Path(log).read_text(encoding='utf-8-sig',errors='replace')
    if 'SSYN-007B incremental XInput isolation FIX7' not in text: return None
    chunks=re.split(r'(?m)^> ',text)
    successful=None
    for c in chunks:
        cmd=c.splitlines()[0] if c.splitlines() else ''
        if '--build ' in cmd and '--target desktop-ui' in cmd and re.search(r'(?m)^\[exit 0\]\s*$',c):
            if re.search(r'Linking CXX executable desktop-ui[\\/]rundir[\\/]ares\.exe',c,re.I):successful=c
    if not successful:return None
    tree=re.findall(r'(?m)^([a-f0-9]{40})\s*\n\s*\[exit 0\]',text)
    if not tree:return None
    # Exact build dir is derived from the command that succeeded, not a guessed latest EXE.
    command=successful.splitlines()[0]
    match=re.search(r'--build\s+\"?([^\"]+?/work/windows(?:-[^/]+)?/cmake-portable[^\s\"]*)\"?\s+--target desktop-ui',command.replace('\\','/'))
    if not match:return None
    suffix=match.group(1).split('/work/',1)[1]
    if '..' in Path(suffix).parts:return None
    return {'log':Path(log),'rundir':Path('work')/suffix/'desktop-ui'/'rundir','tree':tree[-1],'command':command}


def find_build(root):
    for log in sorted((root/'logs').glob('windows-*.log'),reverse=True):
        evidence=build_evidence(log)
        if not evidence:continue
        rd=root/evidence['rundir']; exe=rd/'ares.exe'
        # A successful log and an existing exact rundir are required.
        if not exe.is_file():continue
        package=rd.parents[2]/('package-'+log.stem.removeprefix('windows-'))
        prior=package/'ares.exe'
        if prior.is_file() and sha(prior)!=sha(exe):raise RuntimeError('EXE mismatch between original package and linked rundir; refusing stale binary')
        if exe.stat().st_mtime > log.stat().st_mtime+5:raise RuntimeError('EXE modified after recorded successful link')
        evidence['rundir']=rd
        evidence['prior_package']=str(package) if prior.is_file() else None
        return evidence
    raise RuntimeError('No FIX7 successful link log and matching local ares.exe found. No rebuild was attempted.')


def write_zip(dest, archive, prefix):
    temp=archive.with_name(archive.name+'.partial')
    try:
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for p in sorted(dest.rglob('*')):
                if p.is_file():z.write(p,(Path(prefix)/p.relative_to(dest)).as_posix())
        with zipfile.ZipFile(temp) as z:
            if z.testzip() is not None:raise RuntimeError('ZIP CRC verification failed')
            for p in (dest/'ares.exe',dest/ROM):
                if p.is_file():
                    with z.open((Path(prefix)/p.relative_to(dest)).as_posix()) as f:
                        h=hashlib.sha256()
                        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
                    if h.hexdigest()!=sha(p):raise RuntimeError(f'ZIP hash mismatch: {p.name}')
        os.replace(temp,archive)
    finally:
        temp.unlink(missing_ok=True)
    return archive


def smoke(dest,env):
    logs=dest/'smoke';logs.mkdir(exist_ok=True)
    replay=logs/'start.sfinp';replay.write_text('#sfinp 1\nsystem Mega Drive\ngame SILICON SYNAPSE RUMBLE PROBE\nfile \nstart power\n---\n120 1 Controller Port 1/*/Start\n180 0 Controller Port 1/*/Start\nend 240\n',encoding='ascii')
    results={}
    for mode in ('enabled','disabled'):
        print('ROM trace:',mode,flush=True)
        runenv=env.copy();runenv.update({'ARES_SYNAPSE_TRACE_ONLY':'1','ARES_SYNAPSE':'1' if mode=='enabled' else '0'})
        shot=logs/(mode+'.png')
        rc,raw=run_capture([dest/'ares.exe','--settings-file',logs/(mode+'-settings.bml'),'--system','Mega Drive','--no-file-prompt','--sf-headless','--sf-frames','240','--sf-play',replay,'--sf-shot',f'220,{shot}',dest/ROM],dest,runenv,logs/(mode+'.log'),timeout=90)
        count=raw.count(b'TRACE_ONLY RUMBLE weak=64 strong=200 ms=500')
        png=shot.is_file() and shot.read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
        ok=rc==0 and png and count==(1 if mode=='enabled' else 0)
        results[mode]={'exit':rc,'expected_rumble_requests':1 if mode=='enabled' else 0,'observed_rumble_requests':count,'png_present':png,'trace_check':ok}
        print(results[mode],flush=True)
    results['trace_pass']=all(results[m]['trace_check'] for m in ('enabled','disabled'))
    results['physical_rumble_tested']=False
    results['visual_verdict']='Screenshots require review; trace check is not physical validation.'
    (logs/'results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    return results


def main():
    if os.name!='nt':raise SystemExit('Run FINALIZAR_WINDOWS.bat on the original Windows build machine.')
    root=ROOT;logs=root/'logs';logs.mkdir(exist_ok=True)
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    diagnostic=logs/f'finalizar-{stamp}.log'
    dest=None
    try:
        if sys.prefix==sys.base_prefix or not Path(sys.prefix).resolve().is_relative_to(root/'tools-portable'/'venv-win'):
            raise RuntimeError('Local venv required; run FINALIZAR_WINDOWS.bat')
        evidence=find_build(root)
        print('Recovered successful FIX7 build:',evidence['rundir'],flush=True)
        print('No compiler or download will be started.',flush=True)
        dest=root/'work'/'windows'/('final-'+stamp)
        shutil.copytree(evidence['rundir'],dest)
        shutil.copy2(evidence['log'],dest/'build.log')
        if sha(root/'rom'/ROM)!=ROM_SHA:raise RuntimeError('ROM hash mismatch')
        shutil.copy2(root/'rom'/ROM,dest/ROM)
        shutil.copy2(root/'rom'/'build_rumble_rom.py',dest/'build_rumble_rom.py')
        for name in ('START_RUMBLE.bat','START_TRACE.bat'):
            shutil.copy2(root/name,dest/name)
        win,system=windows_dirs()
        toolbin=root/'tools-portable'/'msys64'/'clang64'/'bin'
        objdump=toolbin/'llvm-objdump.exe'
        if not objdump.is_file():raise RuntimeError('Local llvm-objdump missing')
        toolenv=clean_env(win,system,root/'tools-portable'/'finalizer-home')
        toolenv['PATH']=str(toolbin)+';'+toolenv['PATH']
        def inspect(pe):
            p=subprocess.run([str(objdump),'-p',str(pe)],env=toolenv,cwd=dest,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60,check=True)
            return p.stdout.decode('utf-8','replace')
        report=collect_dlls(dest,toolbin,system,inspect)
        (dest/'imports.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        env=clean_env(win,system,root/'tools-portable'/'runtime-home')
        rc,raw=run_capture([dest/'ares.exe','--version'],dest,env,dest/'startup.log',timeout=30)
        print('Runtime --version exit:',rc,flush=True)
        meta={'ares_upstream':UP,'ares_sf_fix7_commit':FIX7,'patched_git_tree_from_build_log':evidence['tree'],'build_log':evidence['log'].name,'original_rundir':str(evidence['rundir']),'prior_package':evidence['prior_package'],'build':'linked successfully in original log; no rebuild','exe_sha256':sha(dest/'ares.exe'),'rom_sha256':sha(dest/ROM),'runtime_startup_exit':rc,'physical_rumble_tested':False}
        if rc==0:
            meta['trace']=smoke(dest,env)
        else:meta['trace']='not run; executable startup failed'
        (dest/'manifest.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
        archive=root/('ARES_SF_WINDOWS.zip' if rc==0 else 'ARES_SF_WINDOWS_NAO_VALIDADO.zip')
        write_zip(dest,archive,'ares_sf_windows')
        diagnostic.write_text(json.dumps(meta,indent=2),encoding='utf-8')
        print('\nPACKAGE:',archive,'\nSHA256:',sha(archive),flush=True)
        print('ROM TRACE CHECK:', ('PASS' if meta['trace'].get('trace_pass') else 'NOT PASSED') if isinstance(meta['trace'],dict) else 'NOT RUN',flush=True)
        print('Exit 0 means packaging and startup succeeded, not physical rumble. Inspect smoke/results.json and PNGs.',flush=True)
        # Small evidence-only bundle, independently of packaging result.
        evidence_zip=root/'ENVIAR_ARES_WINDOWS_TESTE_PARA_BRODINHA.zip'
        with zipfile.ZipFile(evidence_zip.with_suffix('.tmp'),'w',zipfile.ZIP_DEFLATED) as z:
            for name in ('manifest.json','startup.log','imports.json'):
                if (dest/name).exists():z.write(dest/name,name)
            for p in (dest/'smoke').glob('*'):
                if p.is_file():z.write(p,'smoke/'+p.name)
        os.replace(evidence_zip.with_suffix('.tmp'),evidence_zip)
        print('TEST EVIDENCE:',evidence_zip,flush=True)
        return 0 if rc==0 else 2
    except Exception:
        diagnostic.write_text(traceback.format_exc(),encoding='utf-8');print(diagnostic.read_text(),flush=True)
        archive=root/'ENVIAR_ARES_WINDOWS_FINALIZACAO_ERRO.zip'
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
            z.write(diagnostic,diagnostic.name)
            if dest and dest.is_dir():
                for p in dest.rglob('*'):
                    if p.is_file() and p.suffix.lower() in {'.log','.json','.png','.sfinp'}:z.write(p,p.relative_to(dest).as_posix())
        print('FINALIZATION ERROR:',archive,flush=True)
        return 1

if __name__=='__main__':sys.exit(main())
