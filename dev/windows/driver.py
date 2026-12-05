"""Manual, pinned build driver. No flash, no CI, no global installs."""
import argparse, hashlib, os, shutil, struct, subprocess, sys
from pathlib import Path
BASE = Path(__file__).resolve().parent
WORK = BASE / 'workspace'
LOG = BASE / 'logs'
SRC = WORK / 'Synapse'
IDF = WORK / 'esp-idf'
PINS = {
    'Synapse': ('https://github.com/llioncourt/Silicon-Synapse.git', '6534ae0d94ce88ec33dba2a9492bdc711e28d752'),
    'esp-idf': ('https://github.com/espressif/esp-idf.git', '030c9957dbc5c5a627cf1bb4b2b856f1b6c1343c'),
}
UP = 'e1a9831a875f5313a923160a1379a7ebbfaa2b11'
LAYOUT = [('nvs',1,2,0x9000,0x4000), ('otadata',1,0,0xd000,0x2000), ('phy_init',1,1,0xf000,0x1000), ('factory',0,0,0x10000,0x100000), ('ota_0',0,16,0x110000,0x100000), ('ota_1',0,17,0x210000,0x100000), ('storage',1,130,0x310000,0xf0000)]

def run(args, cwd, log, env=None):
    LOG.mkdir(exist_ok=True)
    with (LOG / log).open('w', encoding='utf-8') as f:
        f.write(repr([str(x) for x in args])+'\n'); f.flush()
        p = subprocess.Popen([str(x) for x in args], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        for line in p.stdout:
            f.write(line); print(line, end='', flush=True)
        rc = p.wait(); f.write(f'\nEXIT={rc}\n')
    if rc: raise RuntimeError(f'Command failed: {log} (exit {rc})')

def git(path, *args):
    return subprocess.check_output(['git','-C',str(path),*args], text=True).strip()

def check(path, pin):
    if git(path,'rev-parse','HEAD') != pin or git(path,'status','--porcelain','--untracked-files=all'):
        raise RuntimeError(f'Wrong revision or dirty checkout: {path}')
    if any(x[0]!=' ' for x in subprocess.check_output(['git','-C',str(path),'submodule','status','--recursive'],text=True).splitlines() if x):
        raise RuntimeError(f'Submodule not pinned: {path}')

def setup():
    WORK.mkdir(exist_ok=True)
    for name,(url,pin) in PINS.items():
        dst=WORK/name
        if not dst.exists():
            run(['git','-c','core.autocrlf=false','clone','--no-checkout','--config','core.autocrlf=false',url,dst], WORK, name+'-clone.log')
            run(['git','-C',dst,'checkout','--detach',pin], WORK, name+'-checkout.log')
        if git(dst,'rev-parse','HEAD')!=pin: raise RuntimeError(f'Wrong pin: {dst}')
        run(['git','-c','core.autocrlf=false','-C',dst,'submodule','update','--init','--recursive'],WORK,name+'-submodules.log')
        check(dst,pin)
    check(SRC/'vendor/BlueRetro',UP)

def partition_entries(raw):
    entries=[]; digest=False
    for i in range(0,len(raw)-31,32):
        row=raw[i:i+32]
        if row[:2]==b'\xeb\xeb':
            if row[2:16]!=b'\xff'*14 or row[16:]!=hashlib.md5(raw[:i]).digest(): raise ValueError('Partition MD5 mismatch')
            digest=True; break
        if row==b'\xff'*32: break
        magic,typ,sub,off,size,label,flags=struct.unpack('<HBBII16sI',row)
        if magic!=0x50aa or flags: raise ValueError('Unexpected partition entry/flags')
        entries.append((label.split(b'\0')[0].decode('ascii'),typ,sub,off,size))
    if not digest or entries!=LAYOUT: raise ValueError('Not original BlueRetro partition layout')
    return entries

def audit(build):
    raw=(build/'partition_table/partition-table.bin').read_bytes()
    rows=partition_entries(raw)
    apps=list(build.glob('BlueRetro*.bin')); elfs=list(build.glob('BlueRetro*.elf'))
    if len(apps)!=1 or len(elfs)!=1: raise RuntimeError('Expected exactly one app and ELF')
    app=apps[0]; data=app.read_bytes()
    if len(data)<24 or data[0]!=0xe9: raise ValueError('Invalid ESP image header')
    limit=min(r[4] for r in rows if r[1]==0)
    print(f'{app.name}: {len(data)} bytes; OTA capacity {limit}; margin {limit-len(data)}; SHA256 {hashlib.sha256(data).hexdigest()}')
    if len(data)>limit: raise RuntimeError('App does not fit original OTA slots')
    return app,elfs[0]

def build(hw):
    check(SRC,PINS['Synapse'][1]);check(IDF,PINS['esp-idf'][1]);check(SRC/'vendor/BlueRetro',UP)
    if Path(os.environ.get('IDF_PATH','')).resolve()!=IDF.resolve(): raise RuntimeError('Export the pinned SDK first')
    gcc=shutil.which('xtensa-esp-elf-gcc') or shutil.which('xtensa-esp32-elf-gcc')
    if not gcc: raise RuntimeError('Xtensa compiler missing')
    run([gcc,'--version'],WORK,'compiler.log')
    # Unique staging; never reuse stale output or mutate upstream.
    legacy=WORK/('baseline-'+hw)
    experimental=SRC/'build'/('br-'+hw+'-experimental')
    if legacy.exists() or experimental.exists(): raise RuntimeError('Existing staging; archive/remove it explicitly before rebuilding')
    upstream=SRC/'vendor/BlueRetro'
    shutil.copytree(upstream,legacy,ignore=shutil.ignore_patterns('.git','.github','build','sdkconfig','sdkconfig.old'))
    shutil.copyfile(legacy/'configs'/hw/'genesis',legacy/'sdkconfig')
    (legacy/'version.txt').write_text('Baseline '+UP[:12]+' '+hw+'\n',encoding='ascii')
    env=dict(os.environ,BR_HW='_'+hw,BR_SYS='_genesis')
    idf=[sys.executable,IDF/'tools/idf.py']
    for label,stage in [('baseline',legacy),('experimental',experimental)]:
        if label=='experimental': run([sys.executable,SRC/'tools/integrate_wifi.py','--hw',hw],SRC,'stage-experimental.log')
        run(idf+['reconfigure','build'],stage,label+'-build.log',env)
        run(idf+['size'],stage,label+'-size.log',env)
        run(idf+['size-components'],stage,label+'-components.log',env)
        app,elf=audit(stage/'build')
        run([sys.executable,'-m','esptool','--chip','esp32','image_info',app],stage,label+'-image-info.log',env)
        with (LOG/(label+'-ota.txt')).open('w') as f:
            f.write(f'bytes={app.stat().st_size}\ncapacity=1048576\nmargin={1048576-app.stat().st_size}\nsha256={hashlib.sha256(app.read_bytes()).hexdigest()}\n')
        objdump=shutil.which('xtensa-esp-elf-objdump') or shutil.which('xtensa-esp32-elf-objdump')
        if not objdump: raise RuntimeError('Xtensa objdump missing')
        run([objdump,'-h','-t',elf],stage,label+'-sections-symbols.log',env)
        # Full disassembly supports manual cacheless APP CPU call/literal review.
        run([objdump,'-d',elf],stage,label+'-disassembly.log',env)
    print('Both builds and OTA size/layout checks passed. IRAM call graph and physical tests still require review. DO NOT FLASH.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['setup','build']);p.add_argument('--hw',choices=['hw1','hw2'],default='hw1');a=p.parse_args()
    try: setup() if a.mode=='setup' else build(a.hw)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as e:
        print('BLOCKED:',e,file=sys.stderr);sys.exit(1)
