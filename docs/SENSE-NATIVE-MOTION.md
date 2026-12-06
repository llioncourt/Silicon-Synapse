# Silicon Sense Native Motion — design candidate

Status: Windows read-only sensor probe implemented, not yet executed on Ally. The Sonic RC1 ROM implements rumble only. No motion backend, live motion transport or gyro gameplay is claimed. No driver install or emulator rebuild is needed to run the probe.

## Confirmed REV00 native hook

Base SHA256 46160baa06362c711c9f1a5017cb7371026444936c8af5e93a78996cf32ff2a6 (SiliconVault 5769).

At ROM 0x1BA4C, the actual original bytes are `3038 f780 d078 f782 31c0 f780`: the 68000 reads the Special Stage angle ($FFF780), adds the signed rotation speed ($FFF782), and saves the new angle. The analogous exit sequence at 0x1BC12 must not be patched. The angle is consumed by gravity, jumping and layout rendering. Reference: sonicretro/s1disasm AS, `_incObj/09 Sonic in Special Stage.asm`, blob fad4ddd242c815ba63218fdc1025aef3fd8cd479, and `_inc/Special Stage Loading & Drawing.asm`, blob 1cdc35ff1331e774f80357ae238c32808d2b7ebc. No upstream game code is included in this document beyond the short opcode signature needed for revision verification.

A motion hook should keep original signed speed and UP/DOWN/reverse-block behavior, not continuously overwrite $FFF782. Modify the applied angle delta (D0) using a signed tilt-derived component at the normal control routine, retaining the original exit path and the ordinary gamepad. A motion-controlled stop, direction and gain need a deliberate gameplay policy; the original variable is also used by game blocks. Disable motion during demos, pause and transitions. If no sensor or no valid reply, immediately run the original angle calculation. Recenter on a deliberate input. Jump remains a physical button. Prefer calibrated tilt from accelerometer/gyro fusion or Windows inclinometer; gyroscope rate alone integrates drift. Verify axis orientation and actual update cadence with the probe before fixing defaults. No synthetic button presses or host reads/writes of game RAM.

## Interface boundary

- Windows source: `Windows.Devices.Sensors.Gyrometer`, `Accelerometer`, `Inclinometer`. ReportInterval >= MinimumReportInterval, timestamp freshness, clear unavailable status; asynchronous polling/cache in host backend. XInput continues to provide rumble, not motion. Test with OEM driver; do not change it automatically.
- Target: one bounded fast DB9 transaction per active Special Stage frame, under 2 ms as a design goal. Current v1 transaction is about 57 ms and MUST NOT be repeated every frame. Define separately negotiated fast motion capability, new unambiguous TH handshake and checksum-protected signed fixed-point sample; preserve v1 framing/opcodes and legacy pad behavior. Poll cached data, do not wait on OS I/O from the emulated 68000 thread. Return explicit invalid/unavailable/stale status. On absent adapter, bound timeout and restore TH/interrupt state. Replay/savestate should use deterministic recorded samples or disable motion.
- Host sends sensor observations only, never modifies Sonic's RAM or emulated controller input to impersonate tilt. 68000 performs calibration/control and uses real angle for physics and rendering. Existing v1 rumble ROMs must still run unchanged.
- Gates: (1) real probe shows fresh data while tilted; (2) fast transport/legacy compatibility tests including PAL/NTSC and fallback; (3) real ares compile; (4) game ROM hook tests and actual Special Stage play; (5) physical Ally tilt response, vibration and input coexistence. No production or real physical DB9 claim before tests.

References: https://learn.microsoft.com/en-us/uwp/api/windows.devices.sensors.gyrometer.getcurrentreading ; https://learn.microsoft.com/en-us/uwp/api/windows.devices.sensors.accelerometer ; https://github.com/sonicretro/s1disasm/blob/AS/_incObj/09%20Sonic%20in%20Special%20Stage.asm
