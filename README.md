# Silicon Sense Native

**Old hardware. New connections.** A Silicon Forge technology.

Silicon Sense Native is the cartridge-driven extension of **Silicon Sense**. It is not a separate product. The former project name *Silicon Synapse* remains in the historical releases, Git repository path, wire protocol and FIX7 configuration for compatibility; existing ROMs and the validated Ally runtime continue to work unchanged. See [product identity and compatibility](docs/SENSE-NATIVE-IDENTITY.md).

## Current releases

- [Sonic the Hedgehog — Sense Native RC1](games/sonic-the-hedgehog/rev00/RC1/): original REV00, 10 native event hooks and high-intensity bounded rumble. IPS and sources only; model/transport tested, full-game play pending.
- [The Revenge of Shinobi — Rev B RC1](games/revenge-of-shinobi/rev-b/RC1/): first commercial game modification reported working on Ally.
- [Motor Tetris](demos/motor-tetris/): native rumble music demo, reported working on Ally.
- [Sense Native Motion](docs/SENSE-NATIVE-MOTION.md): proposed fast sensor transport; Windows sensor diagnostic implemented, no gyro gameplay yet.

## Historical milestones

Project Frankenstein and Silicon Synapse are historical prototype names. The Native extension is an experimental bidirectional controller-port expansion platform for original consoles, starting with Mega Drive / Genesis and Sega CDX.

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

## SSYN-006 / SSYN-007 — working virtual adapter (2026-12-06)

[SSYN-006 capture validation](docs/SSYN-006.md) · [SSYN-007B Windows validation record](docs/SSYN-007B.md) · [Reproduction and release index](docs/SSYN-007-RELEASES.md).

The pinned ares_sf FIX7 build has been compiled and run on the owner's ROG Ally. A native Motorola 68000 ROM sends Synapse DB9 frames; the emulator's C++ virtual adapter translates those frames to XInput. Physical vibration, the Motor Tetris demo and the Revenge of Shinobi RC1 hack were reported working by the owner. This does not validate the physical ESP32/DB9 firmware.

- [Software bridge, sources and WASM](tools/software-bridge/)
- [Portable Windows/Linux build and finalizer sources](tools/portable-build/)
- [Text diagnostic ROM and test tools](demos/text-diagnostic/) · [isolated test](demos/isolated-test/)
- [Motor Tetris ROM, source and test harness](demos/motor-tetris/)
- [The Revenge of Shinobi Rev B RC1, IPS and source](games/revenge-of-shinobi/rev-b/RC1/)
- [Historical release archives](releases/)

Validated emulator: [ares_sf 5c83d9a](https://github.com/llioncourt/ares_sf/commit/5c83d9a3bd1f3eeedaa3267b96e599df96160987). Separate [integration candidate](https://github.com/llioncourt/ares_sf/tree/synapse-integration) (uncompiled, no merge to main).
