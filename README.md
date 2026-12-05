# Silicon Synapse

**Old hardware. New connections.** A Silicon Forge technology.

Project Frankenstein is the historical prototype name. Synapse is an experimental bidirectional controller-port expansion platform for original consoles, starting with Mega Drive / Genesis and Sega CDX.

- SSYN-001: pinned BlueRetro and framed protocol ([upstream](docs/UPSTREAM.md)).
- SSYN-002: experimental TH transport ([specification](docs/MD_TRANSPORT.md)).
- SSYN-003: opt-in SEGA driver overlay ([details](docs/SSYN-003.md)).
- SSYN-004: Wi-Fi source candidate, single-slot inter-core mailbox, persistent provisioning and read-only local discovery ([details and tests](docs/SSYN-004.md)). Target build and hardware validation pending.

Clone recursively; run make test for previous suites, make test-net for new host tests. Wi-Fi staging is explicitly opt-in via tools/integrate_wifi.py. No automatic workflows or flashable firmware. Never flash an unverified hardware revision.
