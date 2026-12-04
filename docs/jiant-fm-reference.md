# M-VAVE FM-1 with JIANT FM — Reference

## Hardware
The M-VAVE FM-1 is a compact synthesizer with a small keyboard. It takes MIDI over USB and its MIDI input.

## Open-Source Firmware
JIANT FM is free, alternative firmware for the FM-1 by Juan Ignacio Antonucci (Juan Jiant), GPL-3.0-only. It is a fork
of Felucca by Leo Kuroshita (Hügelton Instruments).
- **JIANT:** https://github.com/juanjiant-bit/JIANT
- **Felucca:** https://github.com/hugelton/Felucca
- **Version this project builds on:** V10.8.73 (commit `dfe77f4`)
- **The Launchkey fork used here:** https://github.com/chchatham/JIANT-launchkey
- **Engines:** DRUM-X, ANALOG, PHASE, FM6, VOICE, ANIMAL, MATH, WHEEL, WEST, STRING, ADD, EXT
- **6 tracks**, 64-step sequencer with parameter locks, song mode, MOD matrix

JIANT has a comprehensive MIDI implementation including fixed CCs, 14-bit NRPN for
every automatable parameter, MIDI LEARN (10 slots), DX7 SysEx import, and clock sync.
See `docs/jiant-fm-midi-catalog.md` for a catalog of it, written from JIANT's source and manual.

## Project Goal
Use the Novation Launchkey Mini 25 MK4 as a dedicated controller for the FM-1 running JIANT, with chord, strum and
rhythm pads. The FM-1 (a fork of JIANT) hosts the Launchkey over USB and draws its screen; the Launchkey runs a
patched build of its own firmware that also serves the Neptune Groovebox.
