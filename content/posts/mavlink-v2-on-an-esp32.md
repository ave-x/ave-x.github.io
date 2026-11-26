---
title: MAVLink v2 on an ESP32, from the wire up
slug: mavlink-v2-on-an-esp32
date: 2026-08-02
dek: Implementing a drone telemetry protocol from the specification instead of a library — the framing, the CRC extra byte, and the part where a companion computer becomes the most trusted device on the vehicle.
tags: embedded, mavlink, esp32, protocol, drone
---

I wanted to read live telemetry from a flight controller without a laptop in the loop, and I wanted to understand MAVLink as a protocol rather than as a library I call. Those two wishes produced a few weeks of embedded C, a WebSocket server on a microcontroller, and a much worse opinion of how drones handle trust.

## The frame

MAVLink v2 is a small binary protocol with one clever annoyance: the CRC includes a per-message-type "extra" byte, so you cannot validate a packet without knowing what kind of message it is. The frame looks like this:

| offset | field | size |
| --- | --- | --- |
| 0 | start byte `0xFD` | 1 |
| 1 | payload length | 1 |
| 2 | incompatibility flags | 1 |
| 3 | compatibility flags | 1 |
| 4 | sequence | 1 |
| 5 | system id | 1 |
| 6 | component id | 1 |
| 7 | message id (24-bit, little endian) | 3 |
| 10 | payload | 0–255 |
| 10+n | CRC-16/MCRF4XX, excluding the start byte | 2 |
| 12+n | signature, if signing is enabled | 13 |

The payload is variable length and *truncated*: encoders strip trailing zero bytes, which means your parser has to zero-fill the payload buffer to the message's full size before decoding. This is the first thing that silently breaks a hand-written implementation, and it breaks as garbage values rather than as an error, which is worse.

## CRC extra

Each message type in the MAVLink dialect has a CRC extra byte, generated from the field names and types so that a client and server built against different dialects fail loudly instead of misinterpreting fields. In practice this means your firmware needs the message definitions for the types it cares about — you cannot parse generically from the message id alone.

I extracted the handful of messages I needed — `HEARTBEAT`, `ATTITUDE`, `GLOBAL_POSITION_INT`, `SYS_STATUS`, `VFR_HUD` — and wrote the CRC extra values into a table. It is not elegant, but it is honest about the dependency.

## What the microcontroller adds

The protocol is the easy part. An ESP32 adds three real constraints:

**Memory.** A 255-byte payload plus the JSON serialisation for the WebSocket dashboard is fine, but only if you stop allocating per message. Static buffers, one parser, one queue.

**Timing.** The vehicle sends heartbeats at 1 Hz and attitude updates far faster. If the WebSocket write blocks the task that reads the UART, you drop frames and the dashboard shows stale data that looks live. One task reads and parses, one task serves, and they share a ring buffer with a mutex.

**Backpressure.** A browser tab that stops reading — asleep, backgrounded, on a bad link — will fill a TCP buffer and stall the server. Drop the oldest telemetry rather than block the producer; a dashboard needs the newest attitude, not every attitude.

## The security part

MAVLink has no authentication by default. Any device on the link can send any message to any system or component id, including commands. Signing exists in v2: a 48-bit signature over the packet with a shared key and a monotonic timestamp, which prevents blind injection and replay within a window — but it is a shared secret across the link, not a per-device identity, and the key has to be distributed to every node including the ground station.

That means a companion computer is inside the trust boundary of the vehicle. Mine can read telemetry; by design it could also send commands, which is a lot of authority for a board with a reset button and no display. If you build one, decide early what it is allowed to transmit and make that a hardware-and-code decision, not a policy in a README.

Two things I would change if I built it again: run the dashboard link as a separate access point with its own credentials, and log every frame the companion computer originates, not just the ones it receives. The second one is the difference between "we think the board was fine" and knowing.

Protocols designed for a trusted serial cable do not survive contact with a network. If your companion computer is on the network, so is everything it can reach.
