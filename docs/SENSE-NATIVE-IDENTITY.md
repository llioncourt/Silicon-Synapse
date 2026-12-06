# Silicon Sense Native — product identity

Owner approved the consolidation on 2026-12-06: Silicon Synapse is now Silicon Sense Native, an extension of Silicon Sense.

- Silicon Sense Reactive: existing external profiles infer game events and route sensory effects.
- Silicon Sense Native: game code directly sends hardware requests and reads supported sensor data. For Mega Drive, the first transport is the experimental DB9 TH link.
- Shared capabilities include rumble and future motion, lighting, spatial audio and other peripherals. Only rumble over the virtual adapter is verified by the owner so far.

## Compatibility and repository layout

The physical GitHub repository name remains llioncourt/Silicon-Synapse because the connected GitHub interface cannot rename repositories. Do not create a duplicate repository or rewrite history. Existing paths and releases are preserved. Use the new product name in new documentation, ROMs, launchers, labels and future feature names. Keep protocol version 1, command IDs, old ARES_SYNAPSE, ARES_SYNAPSE_XINPUT and ARES_SYNAPSE_TRACE_ONLY environment variables, and historical artifact names unchanged until a compatibility-tested alias exists. No recompilation merely for branding.

Source layout: core/ and transport/ for wire protocol; tools/ for host tooling and build; demos/ for native demonstrations; games/ for game-specific revision-locked patches; docs/ for specifications and validation; releases/ for exact historical archives. Never publish a commercial game ROM or personal input mappings. Provide IPS/source in Git and a private test package using the owner's own matching ROM.

The known-working ares_sf synapse-rumble FIX7 commit 5c83d9a3bd1f3eeedaa3267b96e599df96160987 stays untouched; integration branch remains a candidate. The Sonic RC1 uses the v1 backend without a rebuild. Native motion needs a separately validated backend/protocol and a cartridge hook; no claim it works yet. No automated workflows.
