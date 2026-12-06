# SSYN-007 reproducible release index

## Validated baseline

- ares_sf upstream ares pin: `0b928930af4cc59ed99e942996f0d3c815379388`.
- Known-good FIX7 emulator fork commit: `5c83d9a3bd1f3eeedaa3267b96e599df96160987` (branch synapse-rumble).
- New integration candidate: `4e916af7b5aef7dc7bdded0d16562adc12269e35` (branch synapse-integration). Contains the newer main and byte-identical Synapse patch blobs renamed 0017–0019. Candidate tree checked, no build or runtime verification. Do not substitute it for the validated build.
- Owner's packaged Windows runtime SHA-256 as reported by the finalizer: `32a2b27db9246c25b087e11e42d68268f6cb93f677120d7f8e7c7666c6c2d8a3`. The package itself is not stored here; it resides on the owner's machine. Linux binary not received.

## Build and archive order

The source directory tools/portable-build is the overlay of PORTABLE FIX4, RECOVERY FIX5, INCREMENTAL FIX6, INCREMENTAL FIX7 and FINALIZAR-WINDOWS, in that order. Exact historical ZIPs are preserved in releases/SSYN-007B and releases/history. Extract the current source directory into a local ASCII path (e.g. C:\\01\\SSYN-007B-Local-Build). Use BUILD_WINDOWS.bat or BUILD_LINUX_WSL.bat, and FINALIZAR_WINDOWS.bat after successful Windows compilation. Do not start a fresh build merely to finalize an already compiled executable. Dependencies are local to the project, Python venv included; WSL requires the OS feature. Historical scripts are not new validation claims; the Windows path was verified on the owner's machine, Linux was not.

## Demos and game patch

Use the existing FIX7 runtime. No external motor calls in the game or music launchers: they enable the virtual adapter; the ROM drives it. Diagnostic launchers may deliberately include direct XInput tests; the isolated test does not. Personal settings BML files are deliberately excluded. Copy your own mapped settings to the filenames required by a launcher (settings-shinobi.bml, settings-motor-music.bml or settings-rumble-global.bml as applicable), or configure the control globally in ares. Do not copy someone else's device-specific assignments. Use a local working directory with the portable tools and runtime in the expected layout; see the accompanying launcher and LEIA-ME files. The release ZIPs for Motor Tetris, isolated test and Shinobi are sanitized versions of the delivered archives; their source and ROM/IPS payloads are preserved. Some historical README files mention the omitted personal configuration or full ROM; those statements refer to the original chat delivery, not the repository distribution.

Shinobi RC1: SiliconVault ID 5539, USA/Europe Rev B, 512 KiB, CRC32 4D35EBE4. Base SHA256 `d2163f1cc7a200075e1129f038a245c421688e2d62afca9934fedeffdf833cf5`. Patched ROM SHA256 `fe60767c32b1e8e03e51174df1fefece6a7b356853c0732926eb3860efb993b7`. The standalone IPS is a compact RLE equivalent (17,101 bytes; SHA256 `623d1e262ba4429883554fb540b0aedcc18b8998fb5c1bd35bdbeb736dfac97e`), verified byte-for-byte against the delivered RC1. Apply to your own matching original or run build_shinobi.py with the matching original. The original IPS is also retained inside the patch-only ZIP. Neither the original game ROM nor the complete patched commercial ROM is included. The owner reported the RC1 working on first attempt with no noticeable stutter on the emulator; not a timing measurement or real hardware validation. The synchronous DB9 implementation can block interrupts for about 57 ms per event; optimize before physical console release.

All published source and binary files in the transfer groups were compared with local Git blob hashes before the commits were pushed. No new build of the game or emulator was performed for this archival task. No Actions created, changed, or dispatched.
