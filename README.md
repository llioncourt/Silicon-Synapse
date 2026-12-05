# Silicon Synapse

**Old hardware. New connections.** A Silicon Forge technology.

Project Frankenstein is the historical prototype name. Synapse is an experimental bidirectional controller-port expansion platform for original consoles, starting with Mega Drive / Genesis and Sega CDX.

## SSYN-001 — foundation

- BlueRetro source pinned as Git submodule under `vendor/BlueRetro` (see [upstream notes](docs/UPSTREAM.md)).
- Portable C protocol core and host tests: CRC-16/CCITT-FALSE, framed requests/responses, capability gating, status and rumble dispatch.

## SSYN-002 — transport prototype

- Experimental TH pulse decoder and four-bit response model; portable host-side exchange routine.
- Legacy passthrough action, explicit opt-in, bounded frame size, invalid-frame rejection and inactivity timeout.
- [Timing specification and limitations](docs/MD_TRANSPORT.md).
- Three native test suites; physical transport, ESP32 firmware, Wi-Fi, ROM and hardware rumble remain unverified.

```sh
git clone --recurse-submodules https://github.com/llioncourt/Silicon-Synapse.git
cd Silicon-Synapse
make test
```

Next: integrate with the pinned BlueRetro driver behind an experimental gate; verify board revision, OTA recovery, signal ownership and timing. No automatic workflows.
