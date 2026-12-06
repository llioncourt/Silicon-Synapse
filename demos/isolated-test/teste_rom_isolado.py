"""Compare identical native Mega Drive ROM runs, without issuing any host motor calls."""
import datetime, hashlib, json, os, secrets, shutil, subprocess, sys, traceback
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from runtime_windows import windows_dirs, clean_env
ROM = 'Silicon-Synapse-Text-Diag.bin'
SHA = '06233d60e08b9ec63c81b4109c2bc4cf3478112df3732c972b9890c4b2503b6c'

def locate(here):
    for root in (here, here.parent):
        for pkg in (root/'ares_sf_windows', here, root):
            if (root/'tools-portable'/'venv-win').is_dir() and (pkg/'ares.exe').is_file():
                return root,pkg
    raise RuntimeError('Existing portable venv or ares.exe not found.')

def trial_env(base, mode):
    env={k:v for k,v in base.items() if not k.upper().startswith('ARES_SYNAPSE')}
    env.update(ARES_SYNAPSE='1', ARES_SYNAPSE_XINPUT='0')
    if mode=='trace_only':env['ARES_SYNAPSE_TRACE_ONLY']='1'
    elif mode!='real':raise ValueError('Unknown trial mode')
    return env

def summarize(raw, mode, rc, automatic, retry, start):
    x=raw.count(b'XINPUT RUMBLE weak=64 strong=200 ms=500')
    t=raw.count(b'TRACE_ONLY RUMBLE weak=64 strong=200 ms=500')
    return dict(mode=mode, exit=rc, xinput_requests=x, trace_requests=t,
                motor_stop_ok=raw.count(b'XINPUT STOP OK'),
                expected_backend_observed=(rc==0 and ((x>0 and t==0) if mode=='real' else (t>0 and x==0))),
                automatic_vibration=automatic, retry_vibration=retry, rom_start_observed=start)

def answer(prompt):
    while True:
        v=input(prompt+' [S/N/?] ').strip().lower()
        if v in ('s','sim','y','yes'):return True
        if v in ('n','nao','no'):return False
        if v in ('?',''):return None

def main():
    root,pkg=locate(HERE)
    if os.name!='nt':raise RuntimeError('Run on Windows.')
    if sys.prefix==sys.base_prefix or Path(sys.prefix).resolve()!=(root/'tools-portable'/'venv-win').resolve():
        raise RuntimeError('Run using the existing local venv.')
    if hashlib.sha256((HERE/ROM).read_bytes()).hexdigest()!=SHA:raise RuntimeError('ROM SHA256 mismatch.')
    logs=root/'logs'/('synapse-isolado-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    logs.mkdir(parents=True)
    report=logs/'RESULTADO.txt'
    def emit(message):
        print(message,flush=True)
        with report.open('a',encoding='utf-8') as f:f.write(message+'\n')
    emit('SILICON SYNAPSE - TESTE ISOLADO (SEM XInput DIRETO)')
    emit('Logs: '+str(logs))
    emit('Duas execucoes da mesma ROM: XInput real e trace-only, ordem sorteada.')
    emit('Em cada uma: espere RESULT, depois aperte START uma vez. Observe START OBSERVED.')
    emit('Feche a janela do ares e responda as tres perguntas no console.')
    emit('Nao ha chamada direta aos motores por este launcher.')
    win,system=windows_dirs()
    base=clean_env(win,system,root/'tools-portable'/'rumble-isolated-home')
    modes=['real','trace_only'];secrets.SystemRandom().shuffle(modes)
    results=[];exit_status=0
    for i,mode in enumerate(modes,1):
        settings=logs/f'teste-{i}.bml';shutil.copy2(HERE/'settings-rumble-global.bml',settings)
        log=logs/f'teste-{i}.log'
        emit(f'\nTESTE {i}/2: espere o automatico, depois pressione START. Feche ares para continuar.')
        try:
            with log.open('wb') as f:
                p=subprocess.Popen([str(pkg/'ares.exe'),'--settings-file',str(settings),'--system','Mega Drive','--no-file-prompt',str(HERE/ROM)],cwd=pkg,env=trial_env(base,mode),stdout=f,stderr=subprocess.STDOUT)
                try:rc=p.wait()
                except KeyboardInterrupt:
                    p.terminate();p.wait(timeout=10);raise
            automatic=answer('Vibrou no automatico?')
            retry=answer('Vibrou ao apertar START?')
            start=answer('A tela mostrou START OBSERVED: YES?')
            result=summarize(log.read_bytes(),mode,rc,automatic,retry,start);results.append(result)
            # Persist the evidence before starting the next trial.
            (logs/'results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
        except BaseException:
            emit(traceback.format_exc());exit_status=1;break
    emit('\n=== RESULTADOS ===')
    for i,result in enumerate(results,1):emit(f'Teste {i}: '+json.dumps(result,ensure_ascii=True))
    if len(results)==2:
        real=next(r for r in results if r['mode']=='real');trace=next(r for r in results if r['mode']=='trace_only')
        emit('ROM -> backend: '+('PASS' if real['expected_backend_observed'] and trace['expected_backend_observed'] else 'NAO CONFIRMADO'))
        physical=real['automatic_vibration'] is True and trace['automatic_vibration'] is False and real['expected_backend_observed'] and trace['expected_backend_observed']
        emit('Vibracao fisica causada pela ROM (relato humano + logs): '+('CONFIRMADA' if physical else 'NAO CONFIRMADA'))
        emit('START emulado: '+('OBSERVADO' if all(r['rom_start_observed'] is True for r in results) else 'NAO CONFIRMADO EM AMBOS'))
    emit('Relatorio: '+str(report))
    return exit_status
if __name__=='__main__':sys.exit(main())
