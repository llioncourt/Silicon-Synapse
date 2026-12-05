# Silicon Synapse

**Old hardware. New connections.** A Silicon Forge technology.

Project Frankenstein is the historical prototype name. Synapse is an experimental bidirectional controller-port expansion platform for original consoles, starting with Mega Drive / Genesis and Sega CDX.

- **SSYN-001:** pinned BlueRetro submodule and portable framed protocol (see [upstream notes](docs/UPSTREAM.md)).
- **SSYN-002:** TH transport model and independent host exchange ([specification](docs/MD_TRANSPORT.md)).
- **SSYN-003:** opt-in SEGA driver source overlay, single-owner session, timeout, P2 preemption and legacy fallback ([implementation and validation](docs/SSYN-003.md)). Native tests pass; ESP32 build and hardware validation are pending. No flashable firmware is delivered.

```sh
git clone --recurse-submodules https://github.com/llioncourt/Silicon-Synapse.git
cd Silicon-Synapse
make test
```

No automatic workflows. Never flash an unverified hardware revision.
