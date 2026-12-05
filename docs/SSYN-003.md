# SSYN-003 - experimental SEGA driver overlay

## Delivered

The upstream commit remains pinned. `tools/integrate.py` stages a clean copy and checks the exact driver blob, then inserts an include and hooks into the original Genesis polling loop only for `--experimental`. Legacy staging does not modify the original driver. Saturn, EA multitap, mouse and ordinary multitap are not supported by the experimental path; it enables only for two normal 3/6-button configurations, using P1 for Synapse and P2 for normal input. No new GPIO direction or pin assignment is introduced. The original upstream pad mapping and turbo code are retained.

The polling loop observes TH, releases the inherited core0 stall before taking over, and dispatches only the pure protocol core on the bare APP CPU (no RTOS/radio calls or shared command mailbox). The overlay uses the existing nibble writer, P1-masked restore and the original P2 path on preemption. Clock timing uses fixed-frequency CCOUNT with wrap-safe fractional-cycle accumulation. Inactivity remains 25 ms; an absolute 100 ms session limit and an additional 100 us bound per legacy inner polling wait apply in the experimental path. The inherited core0 stall handshake itself is not newly bounded. The experiment is disabled by default. Neither Wi-Fi nor rumble is advertised by this adapter backend; PING and CAPS work in the host model, unsupported commands fail explicitly.

## Real local verification

GCC, C11, -Wall -Wextra -Werror, ASan/UBSan, -fno-pie -no-pie: five native executables passed (`test`, `test_md`, `test_host`, `test_sega`, `test_sega_overlay`). The last compiles the actual overlay include against minimal fake GPIO registers; it verifies the device gate, masked restore, timeout. The session model tests host exchange, capability honesty, P2 cancellation, opt-in, recovery, time cap and CCOUNT rollover. Python syntax check passed. The pinned upstream source was retrieved via GitHub and the insertion anchors checked: 15 paired reads, 15 single reads, 14 polling timeout expressions, one next_poll label. This is not an ESP32 build or physical test.

## Reproduce the firmware build manually (not run here)

Use the BlueRetro-specific patched ESP-IDF environment, not an arbitrary stock IDF; upstream references `ghcr.io/darthcloud/idf-blueretro:v5.5.0_2024-12-02` in its original build instructions. From a clone with initialized recursive submodules:

```sh
python3 tools/integrate.py --hw hw1
python3 tools/integrate.py --hw hw1 --experimental
# In the patched ESP-IDF environment, with IDF_PATH/export.sh sourced:
cd build/br-hw1-experimental
BR_HW=_hw1 BR_SYS=_genesis idf.py reconfigure build
```

Use hw2 only for a confirmed matching board. Build the legacy staging separately for comparison. Do not flash either image on the unknown retail board. `idf.py` and `xtensa-esp32-elf-gcc` are absent here; direct GitHub git access fails DNS. No target ELF or BIN was produced. No workflows or flash operations performed.

## Remaining gates

Review target ELF/map for IRAM/DRAM-only call graph (including compiler helpers, literals, memcpy/memset), bare-core stack use, OTA app size (1 MiB upstream), and timing with actual ESP32/logic analyzer. Added polling overhead, simultaneous edges, races with upstream pad-map updates, core0 stall latency, and preservation of 6-button polling require measurement. P2 preemption is sampled, not interrupt-latched; very short pulses may be missed. This is a bring-up candidate, not a production/real-time compatibility claim. Do not add Wi-Fi or Bluetooth side effects on the bare core; a separately tested mailbox to the RTOS core is a later checkpoint. Hardware revision, voltage translation, current budget, OTA recovery and CDX validation are still open.
