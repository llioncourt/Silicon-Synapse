# Silicon Synapse

**Old hardware. New connections.** A Silicon Forge technology.

Project Frankenstein is the historical prototype name. Synapse is an experimental bidirectional controller-port expansion platform for original consoles, starting with Mega Drive / Genesis and Sega CDX.

- SSYN-001: pinned BlueRetro and framed protocol ([upstream](docs/UPSTREAM.md)).
- SSYN-002: experimental TH transport ([specification](docs/MD_TRANSPORT.md)).
- SSYN-003: opt-in SEGA driver overlay ([details](docs/SSYN-003.md)).
- SSYN-004: Wi-Fi source candidate, mailbox and persistent provisioning ([details](docs/SSYN-004.md)); ESP32 build pending.
- SSYN-005: [native diagnostic ROM](rom/Silicon-Synapse-SSYN-005.bin), [source, build and verification notes](docs/SSYN-005.md). Real compiled binary, emulator boot and physical verification pending.

Clone recursively; run make test and make test-net for host tests. Build diagnostic ROM with python3 rom/build.py. No automatic workflows. Never flash an unverified hardware revision.

## SSYN-005B — validated ROM revision

[Revised diagnostic ROM (16 KiB)](rom/Silicon-Synapse-SSYN-005B.bin) · [Independent PicoDrive results and real captures](docs/SSYN-005B.md).

Boot, keyboard navigation and no-Synapse error verified in PicoDrive. ESP32 build and positive physical communication remain pending. Original SSYN-005 binary retained for comparison.

## SSYN-005C — build recovery (blocked)

[Windows build kit](dev/windows/README.md) · [Actual results and OTA audit gates](docs/SSYN-005C.md). Exact ESP-IDF pin identified; host auditor tested. ESP32 builds remain blocked by network/toolchain availability. No firmware delivered.

### SSYN-005C — MD Edition build success

[Verified Windows target build and memory audit](docs/validation/005C-md-build-success.md). Baseline and experimental ESP32 app both compiled; 15,022 bytes IRAM margin, 14,320 bytes OTA slot margin. Hardware, runtime and cacheless execution validation pending. Do not flash unknown hardware.
