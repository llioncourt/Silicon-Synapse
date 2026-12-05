# SSYN-005C — MD-only incremental IRAM recovery (candidate)

The actual Windows experimental build compiled the source objects and bootloader but failed at Xtensa linking. The linker explicitly reported `region iram0_0_seg overflowed by 6616 bytes`. No experimental BIN or ELF was produced. Baseline remains the verified original HW1 Genesis build (see [005C-windows-baseline.md](005C-windows-baseline.md)).

The failed experimental MAP SHA-256 is `a7bb13922256d53abdba2ba3d2fe47ab18b4595afbe890671b567543cd311360`; sdkconfig SHA-256 is `9839d1070a03727ae4f8ee3b2c0f7995aeec6c469a1feb916413cbb9f03090dc`. Both were read from the actual returned Windows archive.

## IRAM attribution from linked input sections in failed MAP

| Driver object | bytes |
|---|---:|
| ps_spi.c.obj | 4763 |
| nsi.c.obj | 3832 |
| maple.c.obj | 3299 |
| npiso_io.c.obj | 2291 |
| snes_spi.c.obj | 1784 |
| pce_io.c.obj | 1457 |
| pcfx_spi.c.obj | 1439 |
| real_spi.c.obj | 725 |
| cdi_uart.c.obj | 5 |
| jvs_uart.c.obj | 5 |
| jag_io.c.obj | 10 |
| wii_i2c.c.obj | 10 |
| Total | 19620 |

These are observed contributions, not measured post-patch savings. Other references and linker alignment can affect actual recovery.

## Candidate source changes

[Source patch](../../patches/ssyn005c-md-only.patch) is relative to the existing SSYN-004 experimental staged tree (not the clean BlueRetro submodule). Its three upstream source blobs were checked against the pinned BlueRetro revision. It removes the multi-console wired dispatch arrays, leaves Genesis dispatch and the Sega timing-critical driver intact, preserves the no-op semantics of Genesis wired RTOS initialization and port configuration, and prevents a stored system override from selecting another console. Wi-Fi/Bluetooth and partition layout are not changed. The original baseline and vendor checkout are not modified.

The separate local Windows Patch 6 archive `Silicon-Synapse-SSYN-005C-Patch-IRAM-MD.zip` (SHA-256 `56e836dd9705e71766eb8d5f0beffac50ca8cb401b0bfc81892520c9c24df3ea`) applies equivalent changes after validating the three upstream blobs, staged content, SDK config and failed MAP. It copies original staged sources and MAP to a backup, retains Ninja objects, and runs `idf.py build` in the existing experimental stage. Eight local Python tests passed (synthetic source fixtures and mocked build orchestration, not ESP32 compilation). No explicit clean or reconfigure. The current Windows build result and measured IRAM savings are pending. The raw archive and Windows launcher ZIP are not committed.

No automated workflows. No claim of OTA runtime, cacheless execution safety, or physical compatibility. Do not flash before those checks.
