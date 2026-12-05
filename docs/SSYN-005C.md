# SSYN-005C — build environment recovery and OTA audit gate

**Status: BLOCKED — no target build, no ESP32 ELF or BIN.**

## Reproducible pins

- Synapse source baseline: 6534ae0d94ce88ec33dba2a9492bdc711e28d752 (SSYN-005B).
- BlueRetro: e1a9831a875f5313a923160a1379a7ebbfaa2b11.
- BlueRetroRoot SDK update: ad49e8b4241eb21815d9734962028d41f18b41d5. Its [docker/Dockerfile](https://github.com/darthcloud/BlueRetroRoot/blob/ad49e8b4241eb21815d9734962028d41f18b41d5/docker/Dockerfile) explicitly selects ESP-IDF 030c9957dbc5c5a627cf1bb4b2b856f1b6c1343c, dated 2024-12-02, consistent with the upstream build image tag v5.5.0_2024-12-02. The SDK [tools/tools.json](https://github.com/espressif/esp-idf/blob/030c9957dbc5c5a627cf1bb4b2b856f1b6c1343c/tools/tools.json) recommends xtensa-esp-elf esp-14.2.0_20241119 for Windows x64 (386316009 bytes, SHA256 62ae704777d73c30689efff6e81178632a1ca44d1a2d60f4621eb997e040e028). The SDK's esp_coex/Kconfig confirms the coexistence option requires Wi-Fi and Bluetooth enabled.

## Actual execution

GitHub connector successfully retrieved upstream metadata and source. Direct git clone/ls-remote failed DNS resolution (exit 128). GHCR access failed DNS (curl exit 6). idf.py, Xtensa compiler and Docker/Podman unavailable. Attempting the new setup and build driver failed before compilation due to missing checkout. No target compiler diagnostics can be claimed. The Windows launchers were not executed on Windows; no PowerShell/cmd runtime here. Five Python unittest checks executed successfully on Linux: original partition layout, corrupted MD5, missing MD5, wrong layout with valid MD5, and app size boundary/invalid header. These use synthetic fixtures only; their file sizes and hashes are NOT target measurements.

## Static review and gates

Original partition table: 4 MiB flash; factory at 0x10000, ota_0 at 0x110000, ota_1 at 0x210000; each app slot 0x100000 (1,048,576 bytes); storage starts 0x310000, size 0xF0000. The actual app size, margin, RAM/IRAM, stack and runtime heap are all unknown until a build and runtime checks. Do not enlarge the OTA slots or change the partition table as a workaround. Upstream linker.lf maps sega_io to noflash; that alone does not prove all reachable code/literals/helpers are safe on cacheless APP CPU. Review actual ELF/map and disassembly including memcpy/memset, function pointers, compiler division helpers, DRAM placement, and flash/NVS operations while the APP CPU polls. Bluetooth/Wi-Fi coexistence, latency, power and boot rollback require real hardware testing. No physical compatibility claimed.

The [portable bootstrap](../dev/windows/README.md) installs the exact upstream SDK into a local tools directory; baseline and experiment stages are separate, fail fast, and never flash. The actual build driver records IDF size/component reports, image info, section/symbol reports and disassembly; validates partition binary MD5 and layout; rejects app images exceeding the original slot. These are planned target gates, not evidence of a completed build. No workflows created.
