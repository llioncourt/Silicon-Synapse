#!/usr/bin/env python3
"""Run existing FIX7 executable, never build/download/install. Native portable venv only."""
import ctypes,datetime,hashlib,json,os,subprocess,sys,time,traceback,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from runtime_windows import windows_dirs,clean_env,run_capture
OLD='Silicon-Synapse-Rumble-Probe.bin';NEW='Silicon-Synapse-Text-Diag.bin'
OLD_SHA='b73f972bdf35b577cd4bb3979655f9d59f24d7d2558d8e0b0560bc1ab7fc41a4'
NEW_SHA='06233d60e08b9ec63c81b4109c2bc4cf3478112df3732c972b9890c4b2503b6c'
class Gamepad(ctypes.Structure):
    _fields_=[('buttons',ctypes.c_uint16),('lt',ctypes.c_uint8),('rt',ctypes.c_uint8),('lx',ctypes.c_int16),('ly',ctypes.c_int16),('rx',ctypes.c_int16),('ry',ctypes.c_int16)]
class State(ctypes.Structure):
    _fields_=[('packet',ctypes.c_uint32),('pad',Gamepad)]
class Motors(ctypes.Structure):
    _fields_=[('left',ctypes.c_uint16),('right',ctypes.c_uint16)]

def find_paths(here):
    here=Path(here).resolve()
    for root in (here,here.parent):
        if not (root/'tools-portable'/'venv-win').is_dir():continue
        for package in (root/'ares_sf_windows',here,root):
            if (package/'ares.exe').is_file():return root,package
    raise RuntimeError('No existing FIX7 package and local venv. Extract over the original build folder (or its ares_sf_windows subfolder).')

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def xinput(system):
    for name in ('xinput1_4.dll','xinput9_1_0.dll'):
        try:
            dll=ctypes.WinDLL(str(system/name));get=dll.XInputGetState;put=dll.XInputSetState
            get.argtypes=(ctypes.c_uint32,ctypes.POINTER(State));get.restype=ctypes.c_uint32
            put.argtypes=(ctypes.c_uint32,ctypes.POINTER(Motors));put.restype=ctypes.c_uint32
            return name,get,put
        except (OSError,AttributeError):continue
    raise RuntimeError('No native XInput DLL could be loaded')

def scan(get):
    slots=[]
    for n in range(4):
        s=State();rc=int(get(n,ctypes.byref(s)));slots.append({'slot':n,'getstate_rc':rc,'connected':rc==0,'buttons_hex':f'{s.pad.buttons:04X}' if rc==0 else None,'start_now':bool(s.pad.buttons&0x0010) if rc==0 else None})
    return slots

def choose(slots,override=None):
    if override is not None:
        if override not in range(4):raise ValueError('Slot must be 0, 1, 2 or 3')
        return override
    return next((s['slot'] for s in slots if s['connected']),0)

def direct_motor(put,slot):
    # Same intensity and duration as the original Mega Drive request.
    rc=stop=None
    try:
        rc=int(put(slot,ctypes.byref(Motors(200*257,64*257))))
        if rc==0:time.sleep(.5)
    finally:stop=int(put(slot,ctypes.byref(Motors(0,0))))
    return {'setstate_rc':rc,'stop_rc':stop,'duration_requested_ms':500,'physical_confirmation':False}

def replay_text():
    return '#sfinp 1\nsystem Mega Drive\ngame SILICON SYNAPSE RUMBLE PROBE\nfile \nstart power\n---\n120 1 Controller Port 1/*/Start\n180 0 Controller Port 1/*/Start\nend 240\n'

def save_json(path,result):path.write_text(json.dumps(result,indent=2),encoding='utf-8')

def main():
    if os.name!='nt':raise SystemExit('Windows only; use the existing portable venv.')
    root,pkg=find_paths(HERE)
    if sys.prefix==sys.base_prefix or not Path(sys.prefix).resolve().is_relative_to(root/'tools-portable'/'venv-win'):
        raise SystemExit('Run the BAT with the existing portable venv.')
    logs=root/'logs'/('rumble-diag-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));logs.mkdir(parents=True)
    result={'physical_vibration_confirmed':False,'package':str(pkg),'roms':{}};archive=root/'ENVIAR_DIAGNOSTICO_RUMBLE_PARA_BRODINHA.zip'
    rc=0
    try:
        print('SILICON SYNAPSE - DIAGNOSTICO TEXTUAL\nNo build. No download. No installation.',flush=True)
        for name,expected in ((OLD,OLD_SHA),(NEW,NEW_SHA)):
            actual=sha(HERE/name)
            if actual!=expected:raise RuntimeError('ROM integrity failure: '+name)
            result['roms'][name]=actual
        win,system=windows_dirs();base=clean_env(win,system,root/'tools-portable'/'rumble-diagnostic-home')
        get=None
        try:
            dll,get,put=xinput(system);slots=scan(get);result['xinput_dll']=dll;result['slots']=slots
            print('\n1. XINPUT: ',dll,flush=True)
            for s in slots:print(f"   Slot {s['slot']}: {'CONNECTED' if s['connected'] else 'NOT CONNECTED'}; GetState={s['getstate_rc']}; Buttons={s['buttons_hex']}",flush=True)
            slot=choose(slots,int(sys.argv[1]) if len(sys.argv)>1 else None);result['selected_slot']=slot
            print(f'   Selected slot {slot}. Direct XInput 500 ms test now...',flush=True)
            result['direct_motor']=direct_motor(put,slot);print('   ',result['direct_motor'],flush=True)
        except Exception:
            result['direct_xinput_error']=traceback.format_exc();print(result['direct_xinput_error'],flush=True);slot=0
            if len(sys.argv)>1:slot=int(sys.argv[1])
            if slot not in range(4):raise ValueError('Invalid slot')
        result['selected_slot']=slot
        env=base.copy();env.update({'ARES_SYNAPSE':'1','ARES_SYNAPSE_XINPUT':str(slot)});env.pop('ARES_SYNAPSE_TRACE_ONLY',None)
        # EXACT previously validated old ROM and replay; real XInput, not trace.
        print('\n2. Original ROM + known START replay + REAL XInput. No manual input.',flush=True)
        replay=logs/'start.sfinp';replay.write_text(replay_text(),encoding='ascii')
        shot=logs/'real-replay.png'
        run_rc,raw=run_capture([pkg/'ares.exe','--settings-file',logs/'replay-settings.bml','--system','Mega Drive','--no-file-prompt','--sf-headless','--sf-frames','240','--sf-play',replay,'--sf-shot',f'220,{shot}',HERE/OLD],pkg,env,logs/'real-replay.log',timeout=90)
        result['real_replay']={'exit':run_rc,'xinput_requests':raw.count(b'XINPUT RUMBLE weak=64 strong=200 ms=500'),'stop_ok':raw.count(b'XINPUT STOP OK'),'trace_only_requests':raw.count(b'TRACE_ONLY RUMBLE'),'screenshot':shot.is_file()}
        print('   ',result['real_replay'],flush=True);save_json(logs/'results.json',result)
        # Check new native text ROM in the actual ares without physical START.
        print('\n3. Text ROM automatic trace-only test (no physical vibration).',flush=True)
        traceenv=env.copy();traceenv['ARES_SYNAPSE_TRACE_ONLY']='1'
        textshot=logs/'text-auto.png'
        text_rc,text_raw=run_capture([pkg/'ares.exe','--settings-file',logs/'text-auto-settings.bml','--system','Mega Drive','--no-file-prompt','--sf-headless','--sf-frames','240','--sf-shot',f'220,{textshot}',HERE/NEW],pkg,traceenv,logs/'text-auto.log',timeout=90)
        result['text_auto_trace']={'exit':text_rc,'trace_requests':text_raw.count(b'TRACE_ONLY RUMBLE weak=64 strong=200 ms=500'),'screenshot':textshot.is_file()}
        print('   ',result['text_auto_trace'],flush=True)
        # Keep the exact settings file the user already configured; no reset.
        settings=pkg/'settings-rumble.bml';result['gui_settings']=str(settings)
        print('\n4. Text ROM: auto-test, live START read and START retry.',flush=True)
        print('   Close ares when finished. Logs will be packaged automatically.',flush=True)
        events=[];previous=None;started=time.monotonic()
        with (logs/'text-rom.log').open('wb') as f:
            gui=subprocess.Popen([str(pkg/'ares.exe'),'--settings-file',str(settings),'--system','Mega Drive','--no-file-prompt',str(HERE/NEW)],cwd=pkg,env=env,stdout=f,stderr=subprocess.STDOUT)
            try:
                while gui.poll() is None:
                    if get is not None:
                        state=State();get_rc=int(get(slot,ctypes.byref(state)));current=(get_rc,bool(state.pad.buttons&0x0010) if get_rc==0 else None)
                        if current!=previous:
                            event={'elapsed_ms':round((time.monotonic()-started)*1000),'getstate_rc':current[0],'start_pressed':current[1]};events.append(event);print('   Physical XInput START:',event,flush=True);previous=current
                    time.sleep(.05)
            finally:
                if gui.poll() is None:gui.terminate();gui.wait(timeout=10)
        result['physical_start_events']=events
        raw=(logs/'text-rom.log').read_bytes();result['text_rom']={'exit':gui.returncode,'xinput_requests':raw.count(b'XINPUT RUMBLE weak=64 strong=200 ms=500'),'stop_ok':raw.count(b'XINPUT STOP OK'),'trace_only_requests':raw.count(b'TRACE_ONLY RUMBLE')};print(result['text_rom'],flush=True)
        if gui.returncode!=0:rc=2
    except Exception:
        result['error']=traceback.format_exc();print(result['error'],flush=True);rc=1
    finally:
        save_json(logs/'results.json',result)
        tmp=archive.with_suffix('.tmp')
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for p in sorted(logs.iterdir()):
                if p.is_file():z.write(p,p.name)
        with zipfile.ZipFile(tmp) as z:
            if z.testzip():raise RuntimeError('Evidence ZIP verification failed')
        os.replace(tmp,archive);print('\nTEST EVIDENCE:',archive,flush=True)
        print('Physical vibration is never inferred from an API success code.',flush=True)
    return rc
if __name__=='__main__':sys.exit(main())
