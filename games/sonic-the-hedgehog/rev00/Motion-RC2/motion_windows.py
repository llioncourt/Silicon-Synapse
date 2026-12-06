"""Incremental manual motion candidate. Uses only the already installed portable toolchain."""
import os,sys,subprocess,pathlib,shutil,hashlib,json,datetime,time,uuid,zipfile,traceback
from motion_runtime_windows import windows_dirs,clean_env,collect_dlls,run_capture
P=pathlib.Path;ROOT=P(__file__).resolve().parent;LOGS=ROOT/'logs';UP='0b928930af4cc59ed99e942996f0d3c815379388'
PATCH=ROOT/'0018-md-sense-native-motion.patch';ROM=ROOT/'Sonic-The-Hedgehog-Sense-Native-Motion-RC2.md'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 if os.name!='nt' or sys.prefix==sys.base_prefix:raise RuntimeError('Windows local venv required')
 LOGS.mkdir(exist_ok=True);win,system=windows_dirs();stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');logs=LOGS/('motion-'+stamp);logs.mkdir()
 if sys.argv[1]=='play':return play(win,system,logs)
 tools=ROOT/'tools-portable'/'msys64';bin=tools/'clang64'/'bin';git=tools/'usr'/'bin'/'git.exe';cmake=bin/'cmake.exe'
 base=ROOT/'work'/'windows';src=base/'ares';build=base/'cmake-portable';old=ROOT/'ares_sf_windows';dest=ROOT/'ares_sf_motion';candidate=ROOT/('ares_sf_motion-candidate-'+stamp)
 for p in (git,cmake,src/'ares'/'md'/'controller'/'sf-synapse'/'bridge.hpp',build/'CMakeCache.txt',old/'ares.exe',ROM):
  if not p.exists():raise RuntimeError('Missing original FIX7 prerequisite: '+str(p))
 if dest.exists():raise RuntimeError('ares_sf_motion already exists; rename that candidate directory before building another. FIX7 is untouched.')
 env=clean_env(win,system,ROOT/'tools-portable'/'motion-build-home');env.pop('ARES_SENSE_MOTION_MAP',None);env.update({'PATH':str(bin)+';'+str(tools/'usr'/'bin')+';'+str(system)+';'+str(win),'MSYSTEM':'CLANG64','GIT_CONFIG_NOSYSTEM':'1'})
 def cmd(args,capture=False,allow=False):
  args=list(map(str,args));print('> '+subprocess.list2cmdline(args),flush=True)
  p=subprocess.Popen(args,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace');out=[]
  with (logs/'build.log').open('a',encoding='utf-8') as f:
   f.write('\n> '+subprocess.list2cmdline(args)+'\n');f.flush()
   for l in p.stdout:print(l,end='',flush=True);f.write(l);f.flush();out.append(l)
   rc=p.wait();f.write(f'\n[exit {rc}]\n')
  if rc and not allow:raise RuntimeError('Command failed: '+str(rc))
  return ''.join(out).strip() if capture else rc
 def g(*a,**kw):return cmd([git,'-C',src,*a],**kw)
 if g('rev-parse','HEAD',capture=True)!=UP:raise RuntimeError('Upstream source pin mismatch')
 g('diff','--quiet');pre=json.loads((ROOT/'motion-preimages.json').read_text());inc=src/'ares'/'md'/'controller'/'sf-synapse'
 for n,h in pre.items():
  if sha(inc/n)!=h:raise RuntimeError('FIX7 source mismatch: '+n)
 if (inc/'motion.hpp').exists():raise RuntimeError('Motion already present in source; refusing duplicate patch')
 cache=(build/'CMakeCache.txt').read_text(encoding='utf-8',errors='replace');line=next((x.split('=',1)[1] for x in cache.splitlines() if x.startswith('CMAKE_HOME_DIRECTORY:INTERNAL=')),None)
 if not line or P(line).resolve()!=src.resolve():raise RuntimeError('Existing Ninja cache points to a different source')
 if sha(ROM)!=json.loads((ROOT/'motion-manifest.json').read_text())['rom_sha256']:raise RuntimeError('Motion ROM hash mismatch')
 # Test and apply only the exact local FIX7 preimage; reverse even on failure.
 g('apply','--check',PATCH.as_posix());applied=False
 try:
  g('apply',PATCH.as_posix());applied=True
  # Windows SDK is compiled only in its existing standalone translation unit.
  probe=logs/'probe.cpp';probe.write_text('#include "motion.hpp"\n#include "bridge.hpp"\nint main(){return sf_synapse::motion_enabled()?1:0;}\n',encoding='ascii')
  cmd([bin/'clang++.exe','-std=c++20','-DNOMINMAX','-I',inc,probe,inc/'xinput.cpp','-o',logs/'probe.exe'])
  cmd([logs/'probe.exe'])
  cmd([cmake,'--build',build,'--target','desktop-ui','--parallel','8'])
  shutil.copytree(old,candidate);new=build/'desktop-ui'/'rundir'/'ares.exe';shutil.copy2(new,candidate/'ares.exe')
  def inspect(p):return subprocess.check_output([str(bin/'llvm-objdump.exe'),'-p',str(p)],env=env,text=True,errors='replace',timeout=60)
  report=collect_dlls(candidate,bin,system,inspect);(logs/'imports.json').write_text(json.dumps(report,indent=2))
  rt=clean_env(win,system,ROOT/'tools-portable'/'motion-runtime-home');rt.pop('ARES_SENSE_MOTION_MAP',None)
  rc,_=run_capture([candidate/'ares.exe','--version'],candidate,rt,logs/'startup.log',30)
  if rc:raise RuntimeError('New runtime startup failed')
  # Same known-good ROM smoke test as FIX7, real ares trace, no physical motors.
  probe_rom=ROOT/'rom'/'Silicon-Synapse-Rumble-Probe.bin'
  if not probe_rom.is_file():raise RuntimeError('Original FIX7 probe ROM missing')
  replay=logs/'start.sfinp';replay.write_text('#sfinp 1\nsystem Mega Drive\ngame SILICON SYNAPSE RUMBLE PROBE\nfile \nstart power\n---\n120 1 Controller Port 1/*/Start\n180 0 Controller Port 1/*/Start\nend 240\n',encoding='ascii')
  for mode in ('enabled','disabled'):
   e=rt.copy();e.update({'ARES_SYNAPSE':'1' if mode=='enabled' else '0','ARES_SYNAPSE_TRACE_ONLY':'1'});shot=logs/(mode+'.png')
   rc,raw=run_capture([candidate/'ares.exe','--settings-file',logs/(mode+'.bml'),'--system','Mega Drive','--no-file-prompt','--sf-headless','--sf-frames','240','--sf-play',replay,'--sf-shot',f'220,{shot}',probe_rom],candidate,e,logs/(mode+'.log'),90)
   if rc or not shot.is_file() or raw.count(b'TRACE_ONLY RUMBLE weak=64 strong=200 ms=500')!=(1 if mode=='enabled' else 0):raise RuntimeError('FIX7 regression trace failed: '+mode)
  (logs/'result.json').write_text(json.dumps({'build':'success','startup':0,'legacy_trace':'pass','physical_motion':'not yet tested','exe_sha256':sha(candidate/'ares.exe')},indent=2))
 finally:
  if applied:
   g('apply','--reverse','--check',PATCH.as_posix());g('apply','--reverse',PATCH.as_posix());g('diff','--quiet')
 candidate.rename(dest);print('MOTION CANDIDATE BUILT: '+str(dest));print('Original FIX7 binary/source preserved. Run JOGAR_SONIC_MOTION.bat.');return 0

def play(win,system,logs):
 exe=ROOT/'ares_sf_motion'/'ares.exe';settings=ROOT/'settings-sense-motion.bml';feed=ROOT/'sensor_feed_motion.ps1'
 for p in (exe,ROM,settings,feed):
  if not p.is_file():raise RuntimeError('Missing '+str(p))
 env=clean_env(win,system,ROOT/'tools-portable'/'motion-runtime-home');env.update({'ARES_SYNAPSE':'1','ARES_SYNAPSE_XINPUT':'0','ARES_SENSE_MOTION_MAP':'Local\\SiliconSenseMotion-'+uuid.uuid4().hex})
 ready=logs/'sensor.ready';stop=logs/'sensor.stop';powershell=system/'WindowsPowerShell'/'v1.0'/'powershell.exe'
 with (logs/'sensor.log').open('wb') as sensorlog,(logs/'ares.log').open('wb') as areslog:
  feeder=subprocess.Popen([str(powershell),'-NoProfile','-ExecutionPolicy','Bypass','-File',str(feed),'-MapName',env['ARES_SENSE_MOTION_MAP'],'-ReadyFile',str(ready),'-StopFile',str(stop)],env=env,stdout=sensorlog,stderr=subprocess.STDOUT)
  try:
   deadline=time.monotonic()+15
   while not ready.exists() and feeder.poll() is None and time.monotonic()<deadline:time.sleep(.1)
   if not ready.exists():raise RuntimeError('No live sensor sample: '+str(logs/'sensor.log'))
   print('SENSOR READY. Hold neutral when entering Special Stage; tilt left/right slowly. D-pad and jump still work.',flush=True)
   rc=subprocess.call([str(exe),'--settings-file',str(settings),'--system','Mega Drive','--no-file-prompt',str(ROM)],cwd=exe.parent,env=env,stdout=areslog,stderr=subprocess.STDOUT)
   print('ares exit:',rc);return rc
  finally:
   stop.write_text('stop')
   try:feeder.wait(5)
   except subprocess.TimeoutExpired:
    feeder.terminate()
    try:feeder.wait(5)
    except subprocess.TimeoutExpired:feeder.kill();feeder.wait()
   print('Logs:',logs)
if __name__=='__main__':
 try:sys.exit(main())
 except Exception:
  LOGS.mkdir(exist_ok=True);(LOGS/'motion-error.log').write_text(traceback.format_exc(),encoding='utf-8');traceback.print_exc();sys.exit(1)
