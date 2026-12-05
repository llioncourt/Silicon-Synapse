# SSYN-006 — virtual DB9 laboratory, first checkpoint

Date: 2026-12-05. Actual PicoDrive 68000 execution with a virtual reference adapter, plus independent host C replay. **Not physical validation, not Xtensa execution.** No workflows or flash operations.

## Defect discovered and fixed

SSYN-005B recognized virtual ACK but inverted every transmitted bit. Recorded invalid request: 5A A5 FE FE FE FE AC 5C 81. The native code at ROM offset 0x23FA is BTST D1,D0 followed by BNE at 0x23FC into the 27-loop (zero-bit) pulse path. Source C is correct; emitted branch is not. LLVM disassembly and measured pulses both support the diagnosis. [fix_rom.py](../virtual-lab/fix_rom.py) only accepts the exact known 16 KiB original SHA-256 and swaps BNE to BEQ, then recomputes Genesis checksum F3B7. Corrected binary [SSYN-005D](../rom/Silicon-Synapse-SSYN-005D-DB9-TEST.bin) SHA-256 da9b0b6722d269b13d1dea2f6f197c37db6f5691bcc1fea8df5158f0b5d7fe8d. It is a binary correction, not a source rebuild; screen title deliberately remains SSYN-005B.

## Actual ROM execution and host replay

PicoDrive pure-JS core from lrusso/Genesis pinned 543586bf21f7855f6cb1614f114e2dfc708954ed, Genesis.js. [Harness](../virtual-lab/picodrive_db9.js) hooks existing I/O read/write functions and converts emulated 68000 cycle counts to microseconds at 7.670454 MHz. Original and corrected ROM both execute real CPU instructions. The adapter is a JS reference model, not the ESP32 binary. Eight explicit checks passed, including positive PING/CAPS/STATUS, absent-adapter rejection (01), corrupt-response CRC rejection (03), incorrect response sequence rejection (04), original ROM failure (02), and three completed sessions. See [results](validation/006-picodrive-results.json) and [framebuffer capture](validation/006-virtual-status.png). STATUS 0x41 is a fixture (READY|BT_INIT), not measured Bluetooth behavior. CAPS 0x02 advertises Wi-Fi only; actual rumble is not implemented in this experimental firmware.

The [captured traces](../virtual-lab/trace.json) comprise 550 actual TH transitions and 63 nibble reads. Observed zero pulse widths 39–41 us, one widths 100–102 us; model inputs within firmware thresholds 30–50 and 90–110 us. These are emulator measurements, not electrical scope measurements.

[Host C replay](../virtual-lab/replay.c) compiled with gcc -std=c11 -O1 -g -fsanitize=address,undefined -Wall -Wextra -Werror, using four files verified byte-for-byte against repository Git blob hashes:
- core/synapse.h d30187efb3f16c2aae32d851d38f0cf8a2ae24bf
- transport/md_link.h ab834922f054cb993a626de1897adf9ce7f6bb1a
- core/net.h d20be3829aef6fabd045d715fca84605238d16ac
- firmware/net_bridge.h 49091119fbcac9cc140b94beac3bd11e1735e0fa

From repository root: gcc -I. -std=c11 -O1 -g -fsanitize=address,undefined -Wall -Wextra -Werror virtual-lab/replay.c -o replay; ./replay virtual-lab/trace.txt

Actual replay result:
```
PASS op=01 seq=1 edges=194 nibbles=21 request_bytes=9 response_bytes=10
PASS op=02 seq=2 edges=178 nibbles=21 request_bytes=8 response_bytes=10
PASS op=03 seq=3 edges=178 nibbles=21 request_bytes=8 response_bytes=10
PASS 3 sessions, 550 actual transitions, 63 response nibbles. Host C only; no Xtensa or radio execution.
```

All request bytes, C-generated response bytes, and each response nibble matched the actual recorded ROM sessions. Captured timing is NTSC model only; PAL, other pad types, P2 preemption, physical levels, real APP CPU execution, cacheless timing, network provisioning, radio coexistence, boot/OTA rollback, runtime heap remain unvalidated.

## Real ESP32 execution next

Espressif ESP-EMU v1.4.0 supports original ESP32 dual-core LX6, Wi-Fi station and BLE, plus GPIO/co-simulation (native). Browser: https://espressif.github.io/esp-emulator/. Classic Bluetooth, firmware's particular raw HCI stack and physical DB9 cannot be assumed supported. Direct binary download failed in the authoring environment. User's actual successful build archive contains the app and partition table but not bootloader/bootloader.bin or ota_data_initial.bin; cannot assemble its exact boot image here. A local Windows package prepares a 4 MiB merged image using these existing files at offsets 0x1000, 0x8000, 0xd000, 0x10000; it verifies known app/partition SHA-256, layout and sizes, records component hashes and opens the browser emulator. Four merge fixture tests passed; real image preparation and Xtensa boot pending. No SDK reinstall or Ninja. The package is not a production flash image.

Mega EverDrive PRO FPGA custom mappers may implement local Synapse-like protocol/mailbox logic, but do not provide ESP32's RF hardware or physical access to controller-port GPIO; do not claim Wi-Fi/Bluetooth replacement.
