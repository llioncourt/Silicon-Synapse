# BlueRetro upstream

Pinned upstream: https://github.com/darthcloud/BlueRetro/tree/e1a9831a875f5313a923160a1379a7ebbfaa2b11

The upstream is archived; software license Apache-2.0, hardware CERN-OHL-P-2.0 as described in upstream README. A Git submodule preserves upstream history and does not install its workflows in this repository. Clone with `git clone --recurse-submodules https://github.com/llioncourt/Silicon-Synapse.git` or run `git submodule update --init --recursive` after clone. Do not use `--remote` until a new revision is explicitly reviewed.

Verified upstream source: `main/wired/sega_io.c` uses P1_TH_PIN 35 and P2_TH_PIN 36 and `sega_genesis_task` samples GPIO and drives pad outputs. This is evidence of console-to-adapter signaling, not evidence of safe extra protocol timing on the retail board. `partitions.csv` specifies 1 MiB factory and OTA app slots; `sdkconfig.defaults` selects 4 MB flash. Commercial hardware may differ. Wi-Fi plus Bluetooth coexistence, image fit and recovery need physical validation. No firmware has been flashed.
