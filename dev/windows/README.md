# Silicon Synapse SSYN-005C — Windows build kit

Status: **blocked in the authoring environment; no ESP32 firmware produced**.
This is a portable bootstrap/build kit, not an offline SDK or an installer for the adapter.

## Windows 10/11 x64

Prerequisites: Git for Windows and Python 3.11 on PATH, internet access and adequate disk space (several GB). Extract to a short writable path. No administrator rights or global SDK configuration intended. Use `SETUP.bat` once to fetch the pinned source/SDK and install SDK tools inside `workspace/idf-tools`. The SDK installer itself is upstream software; Windows execution has not been verified here. `BUILD.bat` exports the local SDK and attempts the original HW1 Genesis baseline first, then the experimental SSYN-004 firmware. `BUILD.bat --hw hw2` is only for a confirmed matching board. The pinned Synapse revision is SSYN-005B, deliberately unchanged for comparison.

- Logs are in `logs/`. The build outputs are in `workspace/baseline-hw1/build/` and `workspace/Synapse/build/br-hw1-experimental/build/` (HW2 changes the directory suffix).
- A failed baseline stops the experimental build. Existing staging directories are rejected, not reused; archive/remove them explicitly before retrying. If setup left an incomplete checkout, remove only that incomplete workspace checkout and retry.
- The driver checks source pins, builds from clean separate stages, records `idf.py size`, `size-components`, ELF sections/symbols/disassembly, esptool image info, and enforces the original partition layout and 1 MiB app limit. Review the map, APP CPU cacheless call graph, stack and actual runtime free heap manually. Passing the size gate is NOT proof of OTA or hardware compatibility.
- Run `python -m unittest -v test_driver` to test the auditor locally. The fixtures are synthetic partition/image-header data, not firmware.
- Never flash the unknown retail adapter. No flash/erase/monitor command or automatic workflow is included.

Pinned SDK: `030c9957dbc5c5a627cf1bb4b2b856f1b6c1343c` (ESP-IDF 2024-12-02). Upstream BlueRetroRoot Dockerfile confirms this exact SDK commit; the recommended Windows Xtensa compiler is `esp-14.2.0_20241119` (`xtensa-esp-elf`).
