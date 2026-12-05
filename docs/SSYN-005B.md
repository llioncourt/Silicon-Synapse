# SSYN-005B — Independent emulator validation

## Result
Experimental 16 KiB diagnostic ROM, boot and UI validated on an independent PicoDrive core, with a standard emulated controller and **no Synapse adapter**. This is not positive DB9 handshake, ESP32, or physical CDX validation.

ROM SHA-256: `6b6d17d266b559cbc3ab81060c2be477d660268e08ee125835fd1beac11ca4c7`
Git blob: `765d081fb8fa39ec762baeeb6fe0cc8d4e7bf8e1`

## Actual captures
- [Original ROM rendering defects](validation/005-original.png)
- [Revised boot](validation/005B-boot.png)
- [SSID entry and masked password](validation/005B-edit.png)
- [PING without Synapse: ERROR 01](validation/005B-no-adapter.png)

Screenshots are the actual 320x224 RGB565 framebuffer from PicoDrive converted to PNG, not recreated UI images.

## Corrections
LLVM 19 M68k optimized output contained condition-code clobbering before conditional branches; initial emulation showed missing text and keyboard elements. Disabled optimization in IR and backend, replaced affected selections with explicit branches and volatile temporaries, simplified keyboard coordinates, stopped clearing the entire plane during updates, corrected input edge tracking, initialized audio/reset, checked request bounds and cleared staging on failure. Wi-Fi provisioning and clear operations now require a validated PING echo before transmission. No success response is synthesized.

## Reproduce the emulator check manually
Use the external independent PicoDrive JS port at https://github.com/lrusso/Genesis/tree/543586bf21f7855f6cb1614f114e2dfc708954ed . Load the revised ROM in that emulator, not the old 005 image. In this validation the generated JS core was instantiated directly, using its exported functions, with minimal host OS imports (no filesystem access; successful fd_write byte count, ignored audio/video notifications). No Synapse device emulation was provided.
1. Load ROM via pico_get_rom_buffer / pico_load_rom; observed return 1. Execute 90 frames.
2. Press A, Right, A, B, C, A. Each input held 6 frames, followed by 8 released frames via pico_set_input.
3. Observe SSID A, one masked password character, cursor key 1, field 1.
4. Press Down five times: key 95 (PING). Press START, release, run 25 more frames.
5. Observe LAST OP 01, ERROR 01, RES 00, STATUS 00. No fake connectivity indication.
6. Read machine state via pico_state_save: WRAM chunk ID 2, 65536 bytes, offset 118 in this build, word-swapped; decode byte pairs. Observed initial empty fields/seq=0; A; AB; A after deletion; field=1/passLen=1; PING key=95; final seq=1, err=1, op=1, seen=1. Actual framebuffer captures above.

## Build and host verification
Two byte-identical builds. M68000 ELF, 149 relocations, 9884 bytes .text, checksum 0xf2b7. Reset vector 0x200; initial stack 0xfffffc. LLVM disassembler recognized compiled .text; manually inspected the startup and DBRA delay opcodes. Host ASan/UBSan UI checks covered 404 directional transitions, editing limits, no-adapter model, double confirmation, PING gate, frame bounds and wiping. Earlier host checks also passed CRC reference, printable ASCII and 200000 division comparisons.

## DB9 timing audit — calculated, not measured
For the low-pulse helper, approximate cycles = 10*n+34 (DBRA and I/O write). Nominal clock NTSC 7.670454 MHz / PAL 7.600489 MHz:
| Count | NTSC us | PAL us |
|---:|---:|---:|
|27|39.63|40.00|
|73|99.60|100.52|
|2290|2989.91|3017.44|
|3820|4984.58|5030.47|
|5350|6979.25|7043.49|
Within intended low-pulse windows on paper. Nibble sampling delay also audited statically. C caller overhead, bus waits, high gaps, complete session duration and actual adapter behavior need logic-analyzer measurements. Positive handshake not exercised.

## Blockers
No ESP-IDF or Xtensa compiler installed. Direct GitHub/Debian network access failed, no Docker/Podman or usable local package cache. Attempted independent emulator installation failed; the JS PicoDrive workaround resolved ROM testing only. No ESP32 ELF/BIN, flash, Wi-Fi, physical rumble, OTA, or hardware compatibility validation. Do not flash an unknown board. No automated workflows.
