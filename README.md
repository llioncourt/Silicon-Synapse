# Silicon Synapse

**Old hardware. New connections.** A Silicon Forge technology.

Project Frankenstein is the historical prototype name. Synapse is an experimental bidirectional controller-port expansion platform for original consoles, starting with Mega Drive / Genesis and Sega CDX.

## SSYN-001 — foundation

- BlueRetro source pinned as Git submodule under `vendor/BlueRetro` (see [upstream notes](docs/UPSTREAM.md)).
- Portable C protocol core and host tests: CRC-16/CCITT-FALSE, framed requests/responses, capability gating, status and rumble dispatch.
- No electrical transport, ESP32 Wi-Fi firmware, physical rumble or ROM has been validated yet.

```sh
git clone --recurse-submodules https://github.com/llioncourt/Silicon-Synapse.git
cd Silicon-Synapse
make test
```

Next: verify the retail board revision and OTA recovery, design legacy-safe TH signaling, validate timing on real CDX, then add Wi-Fi and Bluetooth rumble with measured input latency. No automatic workflows.
