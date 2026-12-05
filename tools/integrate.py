"""Stage pinned BlueRetro with a deterministic source overlay; never flash."""
from pathlib import Path
import argparse, hashlib, shutil, subprocess
PIN = 'e1a9831a875f5313a923160a1379a7ebbfaa2b11'
ROOT = Path(__file__).resolve().parents[1]

def transform(src):
    start = src.index('static void sega_genesis_task(void) {')
    end = src.index('static void sega_saturn_task(void) {', start)
    body = src[start:end]
    assert body.count('cur_in = prev_in = GPIO.in1.val;') == 15
    assert body.count('cur_in = GPIO.in1.val;') == 15
    body = body.replace('cur_in = prev_in = GPIO.in1.val;', 'SN_RESET_SAMPLE();')
    body = body.replace('cur_in = GPIO.in1.val;', 'SN_SAMPLE();')
    assert body.count('++timeout > POLL_TIMEOUT') == 14
    body = body.replace('++timeout > POLL_TIMEOUT', 'SN_POLL_EXPIRED()')
    body = body.replace('    while (1) {', '    SN_INIT();\n    while (1) {', 1)
    assert body.count('next_poll:\n') == 1
    body = body.replace('next_poll:\n', '''#if defined(SYNAPSE_EXPERIMENTAL) && SYNAPSE_EXPERIMENTAL
        goto next_poll;
synapse_session:
        if (lock) {
            core0_stall_end(); lock = 0;
            ++wired_adapter.data[idx].frame_cnt;
            genesis_gen_turbo_mask(idx, &wired_adapter.data[idx]);
        }
        /* No core0 stall during protocol or dispatch. P2 can preempt. */
        {
            int old_p2=sn_p2(cur_in);
            sn_session();
            p1_out0=GPIO.out | ~P1_OUT0_MASK;
            p1_out1=GPIO.out1.val | ~P1_OUT1_MASK;
            cur_in=GPIO.in1.val;
            if(old_p2!=sn_p2(cur_in)) goto p2_poll_start;
        }
#endif
next_poll:
''')
    return src[:start]+'#include "synapse/firmware/sega_integration.inc"\n\n'+body+src[end:]

def main():
    p=argparse.ArgumentParser(); p.add_argument('--hw',choices=['hw1','hw2'],required=True); p.add_argument('--experimental',action='store_true'); a=p.parse_args()
    upstream=ROOT/'vendor/BlueRetro'; dest=ROOT/'build'/('br-'+a.hw+('-experimental' if a.experimental else '-legacy'))
    rev=subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip()
    if rev!=PIN or subprocess.check_output(['git','-C',str(upstream),'status','--porcelain','--untracked-files=all'],text=True).strip():
        raise SystemExit('Upstream must be clean and pinned')
    submodules=subprocess.check_output(['git','-C',str(upstream),'submodule','status','--recursive'],text=True)
    if any(line[0]!=' ' for line in submodules.splitlines() if line):
        raise SystemExit('Initialize pinned nested submodules first')
    if dest.exists(): raise SystemExit(f'Remove existing staging directory explicitly: {dest}')
    shutil.copytree(upstream,dest,ignore=shutil.ignore_patterns('.git','.github','build','sdkconfig','sdkconfig.old'))
    for name in ('core','transport','firmware'):
        shutil.copytree(ROOT/name,dest/'main/wired/synapse'/name)
    driver=dest/'main/wired/sega_io.c'; raw=driver.read_bytes()
    if hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!='e8cf30356aee245825b1b4e0617fc6e4a2f50761':
        raise SystemExit('Unexpected upstream driver blob')
    if a.experimental:
        driver.write_text(transform(raw.decode('utf-8')),encoding='utf-8')
    cm=dest/'main/CMakeLists.txt'
    if a.experimental:
        with cm.open('a') as f: f.write('\nset_source_files_properties("wired/sega_io.c" PROPERTIES COMPILE_DEFINITIONS "SYNAPSE_EXPERIMENTAL=1")\n')
    shutil.copyfile(dest/f'configs/{a.hw}/genesis',dest/'sdkconfig')
    (dest/'version.txt').write_text('Synapse SSYN-003 '+a.hw+'\n')
    print(dest)
if __name__=='__main__': main()
