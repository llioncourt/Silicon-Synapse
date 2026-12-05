# SSYN-005C — first successful Silicon Synapse MD Edition ESP32 build

Date: 2026-12-05. Status: **real target compilation successful; hardware and runtime validation pending**.

Source baseline: SSYN-005B 6534ae0d94ce88ec33dba2a9492bdc711e28d752, pinned BlueRetro e1a9831a875f5313a923160a1379a7ebbfaa2b11 and ESP-IDF 030c9957dbc5c5a627cf1bb4b2b856f1b6c1343c, with SSYN-004 Wi-Fi overlay and SSYN-005C MD-only incremental candidate a01d66ceb5a12b0c782fa3322927f04c32ccde7f. Windows build using Xtensa GCC 14.2.0.

Evidence: user's returned ENVIAR_PARA_BRODINHA.zip (18,710,461 bytes), ZIP CRC check passed. logs/result.txt: EXIT=0. logs/experimental-md-build.log: 11 Ninja steps, only wired_rtos.c, wired_bare.c and main.c recompiled, followed by library link, linker-script generation, ELF link and app image generation. No SDK rebuild. Size, components, disassembly, image-info and OTA checks completed. Eight Windows patch tests passed, separate from target compilation.

| Metric | Baseline original | Synapse MD |
|---|---:|---:|
| App BIN | 605184 | 1034256 |
| OTA slot | 1048576 | 1048576 |
| OTA margin | 443392 | 14320 |
| IRAM used | 126318 | 116050 |
| IRAM available | 131072 | 131072 |
| IRAM margin | 4754 | 15022 |
| Static DRAM used | 55948 | 72576 |
| Static DRAM available | 124580 | 124580 |
| Static DRAM margin | 68632 | 52004 |

IRAM savings vs original: 10268 bytes; vs previous failed link's 6616-byte overflow, approximately 21638 bytes of recovered budget (cross-report accounting may differ). No measured runtime heap or latency. App slot occupancy 98.63%, warning: smallest app partition nearly full. Do not change partition layout merely to fit new services.

## Artifact inspection

- Application BIN: 1034256 bytes, SHA-256 f4b4411d4c80e0419bf22b06d39964f1ba366173ce999b2cbc2f5da2a8f4dbdb
- Xtensa ELF: 9490776 bytes, e_machine=94, SHA-256 1699de931241720ca83b951b6401f2accad24cf556bff85188df4db27b6c3046
- Linker MAP: 8898172 bytes, SHA-256 7ac50680fba9ada61dc2cd3f1f83bbb23fde6ba0c34089f5f581d1a4fdede302
- sdkconfig: 69277 bytes, SHA-256 9839d1070a03727ae4f8ee3b2c0f7995aeec6c469a1feb916413cbb9f03090dc
- Partition binary: 3072 bytes, SHA-256 49265ec0998331dbe5f180e443fd71b24725b34d25c683648bc3787e7fa079b0 (byte-identical to original baseline).

Independent parsing confirmed ESP32 image seven segments, XOR checksum 0x13, appended SHA-256 b50670399e88c6f1ffa8f1ba367da368eacfdfa23b734d43f79f16bf1e76a276, partition MD5 and original factory/OTA slot sizes. SDK config enables Genesis, Bluetooth, Wi-Fi, software coexistence, FreeRTOS unicore, and 4 MiB flash. Symbol report confirms synapse_net_start, esp_wifi_init/start in flash, wired_bare_init in IRAM and synapse_state in DRAM. This is not a complete cacheless call-graph audit.

## Next gates

No device flashed. This is an application image, not a full factory flash image or a Mega Drive ROM. No boot/OTA-runtime, hardware board revision, DB9 timing, Wi-Fi connectivity, Bluetooth coexistence, runtime heap, rollback or physical compatibility proof. Preserve incremental build state. Audit all APP CPU call paths and flash operations; measure free heap and latency on identified hardware before distributing firmware as usable. Keep original baseline intact. Raw archive and binary were inspected locally, not committed here. No workflows created.
