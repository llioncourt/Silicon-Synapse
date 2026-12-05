# SSYN-002 — experimental Mega Drive transport

This is a timed logic model and portable host library, not a physical GPIO driver or flashable firmware. Explicit opt-in only (disabled in normal gameplay integration). No claim of legacy compatibility on real hardware yet.

## Signal ownership

Console drives TH; D0..D3 remain console inputs and adapter outputs. Never reverse the data bus. Leave other pad pins alone. Normal pad driver remains active throughout the negotiation signature; after entry it must yield D0..D3 and restore its current pad state on MD_PAD (including timeout). Serialize edge, tick and service; never execute network or Bluetooth I/O from timing-critical code. Validate commercial PCB, levels and timing before enabling.

## Transaction (nominal microseconds)

1. TH high idle >=10000; low pulses 3000, 5000, 3000, 7000, separated by 1000 high. Tolerance +/-200 per low and high gap. The first four pulses must not change pad outputs.
2. After 50 high, host clocks low 60 and samples nibble A after 20. No ACK -> abort.
3. Request bytes LSB first; 50 high, then 40 low for 0, 100 low for 1. A5 5A/version/op/sequence/length/payload/CRC from v1 codec.
4. Adapter validates frame and queues request. Host waits 5000 high while service produces bounded response. For Wi-Fi operations, future command model must return queued/busy and poll asynchronously; do not block.
5. Adapter sends low nibble first, D0..D3; host clocks low 60, samples after 20, high 50. Header yields response length. Validate CRC, sequence, op; return to legacy after final nibble. Inactivity >25000 or invalid timing aborts. Host failure leaves TH high for 26000.
6. This is a deliberately slow, synchronous bring-up protocol: even a small ping takes tens of milliseconds (negotiation alone ~31 ms). Not suitable for continuous gameplay or multiplayer yet. Future persistent/nonblocking sessions, duplicate-command suppression, and stronger discovery than a single ACK nibble are needed. CRC detects accidental corruption, not hostile traffic. A response lost after dispatch does not prove command was not executed; do not automatically retry side effects.

## Verification

Host GCC with -Wall -Wextra -Werror and AddressSanitizer/UndefinedBehaviorSanitizer: all three suites executed successfully. Tests include 10000 synthetic legacy pulses (not traces from retail games), disabled mode, invalid handshake, CRC rejection, wrap, stalled TH, timeout, premature clock, independent host response sizing, absent adapter, response corruption, and rumble callback invocation. No physical vibration was produced; backend is a test double. No ESP-IDF or 68000 ROM was built at this checkpoint. Direct git network unavailable in build environment, published via GitHub connector. 
