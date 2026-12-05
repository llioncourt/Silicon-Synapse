# SSYN-005C — actual Windows baseline result, 2026-12-05

Status: **baseline compiled and independently inspected; experimental staging failed before compiler invocation.**

Evidence: returned Windows build archive containing original application BIN, Xtensa ELF, linker MAP, sdkconfig, partition table and IDF/esptool reports. Archive CRC verified locally. Source pins: Synapse 6534ae0d94ce88ec33dba2a9492bdc711e28d752; BlueRetro e1a9831a875f5313a923160a1379a7ebbfaa2b11; ESP-IDF 030c9957dbc5c5a627cf1bb4b2b856f1b6c1343c. Xtensa GCC 14.2.0 esp-14.2.0_20241119 executed. HW1 Genesis configuration. No device flashed.

| Metric | Actual |
|---|---:|
| App BIN bytes | 605184 |
| Original app slot capacity | 1048576 |
| OTA size margin | 443392 |
| IRAM used / available | 126318 / 131072 |
| IRAM margin | 4754 |
| Static DRAM used / available | 55948 / 124580 |
| Static DRAM margin | 68632 |

App SHA-256 independently verified: 49499fba3f5e622a8c1737dd15221d608cc73428674cc920870333dfa812ff0e.
ELF SHA-256: f62eeb72fa697ea972539d1646b199a4261bc39d29c59251ee2e9fae70a2e797. ELF machine = 94 (Xtensa).
MAP SHA-256: adc0704a6755cd0229115c3d559a6dac2619261dd45b8a9d40ed4e396d4f339d.
Partition SHA-256: 49265ec0998331dbe5f180e443fd71b24725b34d25c683648bc3787e7fa079b0.
sdkconfig SHA-256: c96f460bd5140468dcfdefad5446ac2e197b4c897957f3bbeae880abf84e701d.

The baseline partition table MD5 and original layout passed the local audit. Returned esptool report confirms valid image checksum and validation hash. Baseline build, size, size-components, image-info and disassembly succeeded. Windows auditor/orchestration tests: 11/11, distinct from target execution. Static DRAM margin is not a runtime free-heap measurement. IRAM is already 96.37% occupied; cacheless APP CPU call graph and runtime safety remain unresolved.

Experimental staging failed with `AttributeError: 'types.SimpleNamespace' object has no attribute 'ignore_patterns'`. No experimental ELF/BIN or measured delta yet. A local resume patch restores the missing shutil interface, verifies hashes for the existing baseline, and attempts only the experimental build. Its 16 host auditor/orchestration tests (including fixtures and control-flow mocks) passed on Linux. Windows execution remains pending. No target build simulated, no physical compatibility or OTA runtime claim, no workflow added.

Original build evidence was inspected from the user's returned archive; raw logs and binaries are not included in this commit.
