"""Launch the cartridge in the existing FIX7 ares; no direct XInput calls."""
import datetime, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from runtime_windows import windows_dirs, clean_env
ROM='Silicon-Synapse-Motor-Tetris.bin'
ROM_SHA='0b886047e85a5cf8908c15583a57ac2cb8e0309b0ef8a1d777a52d0cccadacdd'

def locate(here):
    for root in (here,here.parent):
        if not (root/'tools-portable'/'venv-win').is_dir():continue
        for pkg in (root/'ares_sf_windows',here,root):
            if (pkg/'ares.exe').is_file():return root,pkg
    raise RuntimeError('ares.exe nao encontrado. Extraia na pasta principal do FIX7.')

def summarize(raw,score,trace,rc):
    mode='TRACE_ONLY' if trace else 'XINPUT'
    pattern=rb'\[Synapse\] (XINPUT|TRACE_ONLY) RUMBLE weak=(\d+) strong=(\d+) ms=(\d+)'
    found=[(m.decode(),int(w),int(s),int(ms)) for m,w,s,ms in re.findall(pattern,raw)]
    expected=[(mode,n['weak'],n['strong'],n['ms']) for n in score if n['note']!='STOP']
    return {'exit':rc,'backend':mode,'expected_notes':len(expected),'observed_notes':len(found),'sequence_match':found==expected,'stop_ok_messages':raw.count((mode+' STOP OK').encode()),'physical_rumble':'NOT_MEASURED'}

def main():
    if os.name!='nt':raise RuntimeError('Este launcher usa o ares Windows existente.')
    root,pkg=locate(HERE)
    if Path(sys.prefix).resolve()!=(root/'tools-portable'/'venv-win').resolve() or sys.prefix==sys.base_prefix:raise RuntimeError('Use o BAT para executar no venv portatil existente.')
    if hashlib.sha256((HERE/ROM).read_bytes()).hexdigest()!=ROM_SHA:raise RuntimeError('ROM SHA256 incorreto.')
    trace='--trace' in sys.argv[1:]
    score=json.loads((HERE/'score.json').read_text(encoding='utf-8'))
    logs=root/'logs'/('motor-music-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));logs.mkdir(parents=True)
    log=logs/'ares.log';settings=logs/'settings.bml'
    shutil.copy2(HERE/'settings-motor-music.bml',settings)
    win,system=windows_dirs();env=clean_env(win,system,logs/'home');env.update(ARES_SYNAPSE='1',ARES_SYNAPSE_XINPUT='0')
    if trace:env['ARES_SYNAPSE_TRACE_ONLY']='1'
    print('SILICON SYNAPSE - MOTOR TETRIS',flush=True)
    print('37 notas / cerca de 16 segundos / inicio automatico em 3 segundos.',flush=True)
    print('Somente a ROM comanda os motores. Nenhum XInput direto no launcher.',flush=True)
    print('Modo:', 'TRACE ONLY (SEM MOTOR)' if trace else 'XINPUT REAL, SLOT 0',flush=True)
    print('Mantenha o ares em foco e velocidade normal. Feche a janela apos DONE.',flush=True)
    print('Log: '+str(log),flush=True)
    with log.open('wb') as f:
        p=subprocess.Popen([str(pkg/'ares.exe'),'--settings-file',str(settings),'--system','Mega Drive','--no-file-prompt',str(HERE/ROM)],cwd=pkg,env=env,stdout=f,stderr=subprocess.STDOUT)
        try:rc=p.wait()
        except KeyboardInterrupt:
            p.terminate();rc=p.wait(timeout=10)
    result=summarize(log.read_bytes(),score,trace,rc)
    report=json.dumps(result,indent=2);(logs/'resultado.json').write_text(report+'\n',encoding='utf-8');print(report,flush=True)
    print('Relatorio: '+str(logs/'resultado.json'),flush=True)
    return 0 if rc==0 and result['sequence_match'] else 1
if __name__=='__main__':sys.exit(main())
