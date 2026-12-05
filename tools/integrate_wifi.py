"""Stage opt-in Wi-Fi experiment on top of SSYN-003; never flash."""
from pathlib import Path
import argparse, subprocess, sys
ROOT = Path(__file__).resolve().parents[1]

def replace_once(path, old, new):
    src = path.read_text(encoding='utf-8')
    if src.count(old) != 1:
        raise RuntimeError(f'Unexpected anchor in {path}: {old!r}')
    path.write_text(src.replace(old, new), encoding='utf-8')

def overlay(dest):
    base = dest/'main/wired/synapse/firmware'
    replace_once(base/'sega_hook.h', '#include "../transport/md_link.h"', '#include "../transport/md_link.h"\n#include "net_bridge.h"')
    replace_once(base/'sega_hook.h', 'const sn_backend none={0};\n        if(!md_service(&s->link,&none,now))', 'if(!sn_net_service(&s->link,now))')
    replace_once(base/'sega_integration.inc', 'if(r.action==MD_PAD) {sn_restore_p1(sn_p1(pins));return;}', 'if(r.action==MD_PAD) {net_wipe(synapse_state.link.rx,sizeof(synapse_state.link.rx));net_wipe(synapse_state.link.request.data,sizeof(synapse_state.link.request.data));sn_restore_p1(sn_p1(pins));return;}')
    main = dest/'main/main.c'
    replace_once(main, 'static uint32_t chip_package', 'extern void synapse_net_start(int bt_initialized);\nstatic uint32_t chip_package')
    replace_once(main, '    if (wired_adapter.system_id < WIRED_MAX) {\n        wired_rtos_init();', '    #ifndef CONFIG_BLUERETRO_BT_DISABLE\n    synapse_net_start(err == 0);\n    #else\n    synapse_net_start(0);\n    #endif\n\n    if (wired_adapter.system_id < WIRED_MAX) {\n        wired_rtos_init();')
    with (dest/'main/CMakeLists.txt').open('a',encoding='utf-8') as f:
        f.write('\ntarget_sources(${COMPONENT_LIB} PRIVATE "wired/synapse/firmware/net_runtime.c")\n')
    cfg = dest/'sdkconfig'
    src = cfg.read_text(encoding='utf-8')
    src = '\n'.join(line for line in src.splitlines() if 'CONFIG_ESP_COEX_SW_COEXIST_ENABLE' not in line)
    cfg.write_text(src+'\nCONFIG_ESP_COEX_SW_COEXIST_ENABLE=y\n',encoding='utf-8')
    (dest/'version.txt').write_text('Synapse SSYN-004 experimental\n')

def main():
    p=argparse.ArgumentParser();p.add_argument('--hw',required=True,choices=['hw1','hw2']);a=p.parse_args()
    subprocess.run([sys.executable,str(ROOT/'tools/integrate.py'),'--hw',a.hw,'--experimental'],check=True)
    dest=ROOT/'build'/('br-'+a.hw+'-experimental');overlay(dest);print(dest)
if __name__=='__main__':main()
