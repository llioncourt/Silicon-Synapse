#!/usr/bin/env python3
"""Run real ROM on the built Linux executable with explicit trace-only motor sink."""
import os,pathlib,shutil,subprocess,sys
P=pathlib.Path
root=P(sys.argv[1]).resolve() if len(sys.argv)>1 else P(__file__).resolve().parent
exe=root/'bin'/'ares';rom=root/'Silicon-Synapse-Rumble-Probe.bin';logs=root/'smoke';logs.mkdir(exist_ok=True)
if not exe.is_file() or not rom.is_file():raise SystemExit('Missing executable or ROM')
if not os.environ.get('DISPLAY') and not shutil.which('xvfb-run'):raise SystemExit('No DISPLAY or xvfb-run; smoke not run')
record=logs/'start.sfinp';record.write_text('#sfinp 1\nsystem Mega Drive\ngame SILICON SYNAPSE RUMBLE PROBE\nfile \nstart power\n---\n120 1 Controller Port 1/*/Start\n180 0 Controller Port 1/*/Start\nend 240\n')
base=os.environ.copy();base.pop('ARES_SYNAPSE_XINPUT',None);base['ARES_SYNAPSE_TRACE_ONLY']='1'
results=[]
for mode in ('enabled','disabled'):
    env=base.copy();env['ARES_SYNAPSE']='1' if mode=='enabled' else '0'
    home=logs/('home-'+mode);home.mkdir(exist_ok=True);env['HOME']=str(home);env['XDG_CONFIG_HOME']=str(home/'config');env['XDG_DATA_HOME']=str(home/'data')
    shot=logs/(mode+'.png');shot.unlink(missing_ok=True)
    cmd=[str(exe),'--system','Mega Drive','--no-file-prompt','--sf-headless','--sf-frames','240','--sf-play',str(record),'--sf-shot',f'220,{shot}',str(rom)]
    if not env.get('DISPLAY'):cmd=['xvfb-run','-a',*cmd]
    try:
        p=subprocess.run(cmd,cwd=exe.parent,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
        raw=p.stdout;rc=p.returncode
    except subprocess.TimeoutExpired as e:raw=e.stdout or b'';rc=124
    (logs/(mode+'.log')).write_bytes(raw)
    count=raw.count(b'TRACE_ONLY RUMBLE weak=64 strong=200 ms=500')
    ok=rc==0 and shot.is_file() and (count==1 if mode=='enabled' else count==0)
    results.append(ok);print(f'{mode}: exit={rc}, rumble events={count}, screenshot={shot.is_file()}, trace check={ok}')
# Trace proves a motor request reached the test sink; screenshots still need review.
print('No physical vibration was tested. Review enabled/disabled PNGs for ROM verdict.')
sys.exit(0 if all(results) else 1)
