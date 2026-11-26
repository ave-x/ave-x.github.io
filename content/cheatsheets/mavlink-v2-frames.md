---
title: MAVLink v2 frame reference
slug: mavlink-v2-frames
area: Field
date: 2026-10-30
updated: 2026-10-30
dek: The bytes, the CRC extra, and the truncation rule that breaks hand-written parsers.
tags: embedded, mavlink, protocol, drone
---

A short desk reference for reading MAVLink v2 off the wire, written while implementing it on an ESP32 rather than calling a library.

## Frame

| offset | field | size | notes |
| --- | --- | --- | --- |
| 0 | start byte | 1 | always `0xFD` in v2 |
| 1 | payload length | 1 | 0–255, actual bytes sent |
| 2 | incompat flags | 1 | 0x01 = signed |
| 3 | compat flags | 1 | ignore if unknown |
| 4 | sequence | 1 | wraps at 255, per-link |
| 5 | system id | 1 | sender |
| 6 | component id | 1 | sender |
| 7 | message id | 3 | little endian, 24-bit |
| 10 | payload | n | see truncation |
| 10+n | checksum | 2 | CRC-16/MCRF4XX, excludes start byte |
| 12+n | signature | 13 | only when signed |

## The two things that bite

**Payload truncation.** Encoders strip trailing zero bytes. Decode into a zero-filled buffer sized to the message definition, never the frame length. Get this wrong and fields silently read as garbage rather than raising an error.

**CRC extra.** Each message type has an extra byte derived from its field layout. The checksum covers the frame *and* that byte, so a parser needs the dialect definitions — you cannot validate generically from the message id.

## Signing, briefly

48-bit signature over the packet with a shared key and a monotonic timestamp. It prevents blind injection and replay inside a window; it is not per-device identity, and every node on the link holds the key.

## Checks while debugging

- Heartbeat present at ~1 Hz from every component you expect.
- Sequence gaps without checksum failures usually mean a lossy link, not a parser bug.
- A CRC failure on exactly one message type means the dialect definition is wrong or the payload length is.
- If signed packets fail, check the timestamp window before the key.
