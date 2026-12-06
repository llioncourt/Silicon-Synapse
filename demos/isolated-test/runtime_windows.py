"""Windows runtime validation without environment-dependent SystemRoot or host tools."""
import ctypes
import os
from pathlib import Path
import re
import shutil
import subprocess


def windows_dirs():
    if os.name != 'nt':
        raise RuntimeError('Native Windows required for runtime validation')
    dll = ctypes.WinDLL('kernel32.dll', use_last_error=True)
    from ctypes import wintypes
    def query(name):
        fn = getattr(dll, name)
        fn.argtypes = (wintypes.LPWSTR, wintypes.UINT)
        fn.restype = wintypes.UINT
        buf = ctypes.create_unicode_buffer(32768)
        n = fn(buf, len(buf))
        if not n or n >= len(buf):
            raise ctypes.WinError(ctypes.get_last_error())
        p = Path(buf.value)
        if not p.is_absolute() or not p.is_dir():
            raise RuntimeError(f'Invalid {name}: {p}')
        return p
    return query('GetSystemWindowsDirectoryW'), query('GetSystemDirectoryW')


def clean_env(root, system, home, source=None):
    # Windows process environment is case-insensitive, even when copied from
    # MSYS2 Python's environment into a plain case-sensitive dict.
    env = {str(k).upper():str(v) for k,v in (os.environ if source is None else source).items()}
    for k in tuple(env):
        if k.startswith(('ARES_SYNAPSE','PYTHON','MSYS','MINGW','GIT_','CMAKE','PKG_CONFIG','SDL_')) or k in {'VIRTUAL_ENV','CC','CXX','CFLAGS','CXXFLAGS','LDFLAGS','LIB','LIBPATH','INCLUDE','BASH_ENV','ENV','HOME','USERPROFILE','APPDATA','LOCALAPPDATA','TEMP','TMP'}:
            env.pop(k, None)
    home = Path(home).resolve()
    dirs = {k: home / v for k,v in {'APPDATA':'appdata','LOCALAPPDATA':'localappdata','TEMP':'tmp','TMP':'tmp'}.items()}
    for d in [home,*dirs.values()]: d.mkdir(parents=True,exist_ok=True)
    env.update({k:str(v) for k,v in dirs.items()})
    env.update({'SystemRoot':str(root),'WINDIR':str(root),'PATH':str(system)+';'+str(root),'HOME':str(home),'USERPROFILE':str(home)})
    env.pop('SYSTEMROOT',None)  # replace uppercase spelling, not duplicate it
    env['SystemRoot']=str(root)
    return env


def imports(text):
    return sorted(set(re.findall(r'^\s*DLL Name:\s*([^\s]+)',text,re.I|re.M)),key=str.lower)


def collect_dlls(dest, bin_dir, system, inspect):
    """Collect the real PE dependency closure; never look in host PATH."""
    dest,bin_dir,system=map(Path,(dest,bin_dir,system))
    candidates={p.name.lower():p for p in bin_dir.glob('*.dll') if p.is_file()}
    sysfiles={p.name.lower() for p in system.iterdir() if p.is_file()}
    available={p.name.lower():p for p in dest.iterdir() if p.is_file()}
    queue=[p for p in dest.rglob('*') if p.is_file() and p.suffix.lower() in ('.exe','.dll')]
    seen=set(); report={};missing=[]
    while queue:
        pe=queue.pop();key=pe.resolve()
        if key in seen:continue
        seen.add(key); deps=imports(inspect(pe)); report[str(pe.relative_to(dest))]=[]
        for name in deps:
            if not re.fullmatch(r'[A-Za-z0-9_.+-]+\.dll',name,re.I):
                raise RuntimeError(f'Invalid PE import {name!r}')
            low=name.lower()
            if low in available:where='bundled';queue.append(available[low])
            elif low.startswith(('api-ms-win-','ext-ms-win-')) or low in sysfiles:
                where='Windows system / API set'
            elif low in candidates:
                dll=candidates[low];target=dest/dll.name
                shutil.copy2(dll,target);available[low]=target;queue.append(target);where='copied from portable toolchain'
            else:where='MISSING';missing.append((pe.name,name))
            report[str(pe.relative_to(dest))].append({'dll':name,'source':where})
    if missing:raise RuntimeError('Unresolved DLL imports: '+repr(missing))
    return report


def run_capture(cmd, cwd, env, log, timeout=60):
    cmd=[str(x) for x in cmd]
    try:
        p=subprocess.run(cmd,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
        rc,raw=p.returncode,p.stdout
    except subprocess.TimeoutExpired as e:
        rc,raw=124,e.stdout or b''
    except OSError as e:
        rc,raw=125,str(e).encode('utf-8','replace')
    Path(log).write_bytes(raw+b'\n[exit '+str(rc).encode()+b']\n')
    return rc,raw
