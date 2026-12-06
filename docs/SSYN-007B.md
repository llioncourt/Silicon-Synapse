# SSYN-007B: Windows rumble proof of concept — 2026-12-06

Known working ares_sf branch: synapse-rumble, commit 5c83d9a3bd1f3eeedaa3267b96e599df96160987. Upstream ares: 0b928930af4cc59ed99e942996f0d3c815379388. The FIX7 Windows build succeeded locally on the owner's ROG Ally; the finalizer reported runtime --version exit 0, enabled trace 1 request, disabled trace 0 requests, both screenshots present, packaging exit 0. Owner reported physical rumble on third attempt, Motor Tetris playing, and Shinobi RC1 working on first try without noticeable stutter. These are owner-reported physical observations, not lab measurements or real Mega Drive hardware validation.

Archive: releases/SSYN-007B/Silicon-Synapse-SSYN-007B-FINALIZAR-WINDOWS.zip. It contains the offline finalizer, source and tests. Apply only on top of the existing portable FIX7 installation. No downloads or recompilation in finalization. The generated Windows executable/package is not included (it resides on the owner's machine).

No Lua or host RAM polling for gameplay rumble: 68000 ROM sends DB9 TH pulses; the virtual adapter decodes Synapse frames; an isolated C++ translation unit invokes XInput. TRACE_ONLY is not physical proof. Linux build and physical DB9 firmware remain unvalidated. Real hardware must not be flashed without validation.

No automatic workflows are created or modified. Keep the validated ares branch pinned until compatibility with the newer main is tested.
