# Launchkey FM-1

A **Novation Launchkey Mini 25 MK4** as a dedicated controller for the **M-VAVE FM-1** running
**[JIANT FM](https://github.com/juanjiant-bit/JIANT)**, with no computer between them. The FM-1 hosts the
keyboard over USB, draws the Launchkey's screen, puts its own pages on the eight knobs, and plays drums and
chords from the sixteen pads with pressure.

![The Launchkey's pads lit by the FM-1 on a drum track](docs/mockups/camera-launchkey-drum-pads.jpg)

This repository is the Launchkey half and the documentation. It builds on the work of other people, and
none of it would exist without them:

- **JIANT FM** is by **Juan Ignacio Antonucci (Juan Jiant)**. It is a fork of **Felucca** by
  **Leo Kuroshita (Hügelton Instruments)**. All of the sound, the sequencer and the FM-1's interface are
  theirs. See [Credits](#credits).
- The **Launchkey Mini MK4** and its firmware are **Novation's**. Nothing of Novation's is in this
  repository. See [What is not here](#what-is-not-here-and-why).

## What it does

| | |
|---|---|
| **Screen** | The FM-1 draws the Launchkey's 128 × 64 display: the selected track, eight values under the eight knobs |
| **Knobs** | Two of JIANT's pages side by side (ENGINE, ENV+FILTER, SENDS+PLAY, LFO, MOD+MACROS), FM operator levels and ratios on FM6 tracks, and an EXPAND view that puts a few of JIANT's built-in engine constants on knobs |
| **Pads, drum track** | The eight drum sounds, each taking pad pressure its own way (drive, roll, open, close, dive, tone, morph) |
| **Pads, synth track** | Scale chords, strummed by how hard you hit; capture your own chord by holding keys and a pad; kept in the FM-1's flash |
| **Buttons** | Track, view, transport, record, scale, arp, fine and coarse knob steps |
| **Keys** | Follow the track selected on the FM-1 |

The full description is the manual: **[docs/manual/Launchkey-FM1-Manual.pdf](docs/manual/Launchkey-FM1-Manual.pdf)**
([HTML source](docs/manual/manual.html)). A printable panel overlay is in [docs/overlay/](docs/overlay/).

## Status

A personal project, shared in case it is useful. **Work in progress.**

- Working on real hardware with a Mac relaying between the two devices (the "tunnel", below): screens,
  knobs, views, drum and chord pads, pressure responses. Most of that was measured with the Launchkey's
  simulated input and the FM-1's USB audio, not judged by hand.
- The direct link (no computer) works with one specific adapter (below) on one setup. It has had far less
  testing than the tunnel.
- Pad thresholds and feel are tuned to simulated presses, not fingers. The FM-1's audio load with the fork
  has not been measured.
- Tested with exactly one Launchkey Mini 25 MK4 on stock firmware **1563** and one FM-1 on JIANT **V10.8.73**.
  Other Launchkey models, other firmware versions and newer JIANT releases are untested.

## How it is put together

1. **The FM-1 side: a fork of JIANT.** <https://github.com/chchatham/JIANT-launchkey> (GPL-3.0-only, as
   JIANT). The FM-1 becomes the Launchkey's host *application*: it speaks the MIDI interface Novation
   documents for the MK4 (application mode, relative encoders, pad pressure, the screen bitmap message).
   Bluetooth is removed from that fork to make room.
2. **The Launchkey side: this repository.** A small set of patches to the Launchkey's own firmware
   (`patches/`, `tools/build_hybrid_fw.py`), on top of the
   [Neptune Groovebox](https://github.com/chchatham/neptune-groovebox) build, which is where the firmware
   map, the patch method, the update tools and the debug interface come from. The result ("hybrid", tag
   `HY6`) serves both the Neptune Groovebox app and the FM-1. Stand-alone it adds three banks of knob
   assignments for JIANT's fixed CCs, a status screen, and a continuous pressure rainbow on the pads.
3. **The tunnel (optional, macOS).** `tools/tunnel/` relays between the two devices when both are plugged
   into a Mac and plays the FM-1's USB audio through the Mac's output. It exists for development and
   testing; nothing needs it for playing.

The patched Launchkey firmware is what makes pad pressure and a host-owned screen possible, but the FM-1
fork talks to the keyboard through Novation's documented interface. A Launchkey on stock firmware has not
been tried against the fork.

## Hardware you need

- A Novation Launchkey Mini 25 MK4 and an M-VAVE FM-1.
- For the direct link: the FM-1 does not power its USB port and does no USB-C negotiation. What worked is a
  passive **power-injecting OTG adapter** (an AuviPal 2-in-1 micro-USB OTG + power adapter) with a
  micro-USB-to-USB-C adapter into the FM-1, the Launchkey on the adapter's USB-A socket and a 5 V charger on
  its micro-USB socket. A laptop-style USB-C hub (UGREEN 5-in-1) did **not** work. Other hubs are untested.
- A Mac for building and installing. Nothing here has been run on Linux or Windows.

## Building and installing

**Read this first.** Both devices get custom firmware. You do this at your own risk; neither Novation nor
M-VAVE supports it, and neither do the authors of JIANT or Felucca. A Launchkey build that transfers
correctly but cannot run USB and its update handler **cannot be recovered over USB**; it needs the hardware
bootloader. Read [docs/launchkey-mk4-firmware-rules.md](docs/launchkey-mk4-firmware-rules.md) before
flashing anything. No ready-made firmware is offered for either device.

### The Launchkey

Needs `arm-none-eabi-gcc` (binutils included) and Python 3.

```sh
# 1. Both repositories side by side
git clone https://github.com/chchatham/neptune-groovebox
git clone https://github.com/chchatham/launchkey-fm1
cd launchkey-fm1
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 2. Novation's own update file for firmware 1563, which you download from Novation:
#    put launchkeyminimk4-firmware-1563.syx in ../neptune-groovebox/firmware/ (git-ignored there)

# 3. The Neptune base build (tag NPF)
(cd ../neptune-groovebox/neptune-patches && ./build.sh)
.venv/bin/python ../neptune-groovebox/tools/build_neptune_fw.py NPF

# 4. The hybrid build (tag HY6) -> firmware/hybrid-fw-HY6.syx
.venv/bin/python tools/lkstatus/gen_status.py      # the status pictures -> patches/status.bin
patches/build.sh
.venv/bin/python tools/build_hybrid_fw.py HY6

# 5. Install it (about 30 seconds; do not touch the Launchkey while it runs)
tools/flash_hybrid.sh
```

The build script checks every byte it replaces against the base image and refuses to change anything in the
regions that cannot be recovered remotely. Steps 3 and 4 were checked from clean copies of both
repositories and reproduce the installed build byte for byte.

`tools/flash_hybrid.sh` has only ever been run on a Launchkey that already had the Neptune build (`NPF`) or
an earlier hybrid on it, where the update confirms itself. For the first install from stock firmware,
follow the Neptune Groovebox repository's notes on flashing. To go back, install Novation's firmware with
Novation's own updater.

If the Neptune checkout is somewhere else, set `NEPTUNE_DIR`.

### The FM-1

Build the fork as JIANT is built (its `BUILDING.md`: Docker, the JieLi toolchain and SDK), then install the
package with the FM-1 as a USB device:

```sh
git clone -b launchkey-host-out https://github.com/chchatham/JIANT-launchkey
cd JIANT-launchkey && ./build.sh
python tools/fm1_install.py build/felucca.fwsc --yes
```

Then on the FM-1: MENU › SYSTEM › USB › HOST. It is remembered, and it never locks a computer out: with
nothing answering as a keyboard the port becomes a USB device again by itself within about ten seconds. To
go back to JIANT, use JIANT's own installer. **Back up your projects first.**

### The tunnel (optional)

```sh
tools/tunnel/tunnel.sh install     # a LaunchAgent; pause | resume | status | uninstall
```

## Repository layout

| Path | Contents |
|---|---|
| `patches/` | Assembly for the Launchkey patches: `hybrid.S` (banks, status screen), `rainbow.S` (pad pressure colours); `fm1_init.S` is an earlier stand-alone build, superseded |
| `tools/` | `build_hybrid_fw.py`, `flash_hybrid.sh`, `verify_patches.py`, `test_hybrid.py` (checks through the debug interface), `fm1_config.py` (shared constants) |
| `tools/closedloop/` | Hands-free tests: the relay (`lk_tunnel.py`), audio measurements, the FM-1 identity and host fall-back checks |
| `tools/tunnel/` | The Mac background service and the audio pass-through |
| `tools/fwspace/` | Static search for free space in the stock image (reachability from the vector table) |
| `docs/` | The manual, the overlay, the chord pad design, a catalog of JIANT's MIDI implementation, the hands-on test list, screen renders |
| `docs/launchkey-mk4-*.md` | The Launchkey firmware map, rules, update-file format and control map, copied from the Neptune Groovebox repository, which is their home |
| `.ralph/`, `CLAUDE.md` | The author's working notes and the instructions used with an AI coding assistant, kept because the measured facts and the mistakes in them are useful. They refer to local folders (`external/`, `../NeptuneSoftSynth/`) that are not published |

Much of this code was written with an AI coding assistant (Claude) under the author's direction, and
verified on the two devices as described in the notes.

## What is not here, and why

- **No Novation firmware**, original or patched, and no part of it. The patches are the author's own
  assembly plus a list of offsets; you supply the update file you downloaded from Novation, and the build
  runs on your machine. `firmware/`, `*.syx` and `*.bin` are git-ignored: please do not add them in a pull
  request or attach them to an issue.
- **No Novation documentation.** The Programmer's Reference Guide for the MK4 is Novation's; get it from
  Novation.
- **No M-VAVE firmware and no JieLi SDK files.**
- **No ready-made firmware packages** for either device.

The firmware map and the patches were worked out by studying a device the author owns, in order to make it
work with other equipment.

## Credits

- **JIANT FM**, by Juan Ignacio Antonucci (Juan Jiant): <https://github.com/juanjiant-bit/JIANT>, GPL-3.0-only.
  The FM-1 side of this project is a fork of JIANT V10.8.73. `docs/jiant-fm-midi-catalog.md` is a summary
  written from JIANT's source and documents.
- **Felucca**, by Leo Kuroshita (Hügelton Instruments), which JIANT is built on:
  <https://github.com/hugelton/Felucca>, GPL-3.0-only.
- The authors JIANT itself credits, whose work the fork carries with it: Kerem Kilic (Melodee, the USB host
  code the Launchkey support extends) and recursivefieldinstruments, Charles Vestal, Andre Rezemini (SLOOP),
  Henri David (Optimist), curist, the msfa / Dexed authors, and the others listed in JIANT's
  [LICENSING.md](https://github.com/juanjiant-bit/JIANT/blob/main/LICENSING.md).
- **Novation**, for the Launchkey Mini MK4 and for publishing its Programmer's Reference Guide, which
  documents the MIDI interface the FM-1 fork speaks.
- **Neptune Groovebox**, the sibling project this grew out of: <https://github.com/chchatham/neptune-groovebox>.

If you are one of these authors and something here credits you wrongly or should not be here, please open
an issue and it will be fixed.

## Not affiliated

This is an independent project. It is not affiliated with, endorsed by or supported by Novation, Focusrite,
M-VAVE, Juan Jiant or Hügelton Instruments. "Novation" and "Launchkey", "M-VAVE" and "FM-1", "JIANT",
"Felucca" and "Hügelton Instruments" are names or trademarks of their owners, used here only to say what
this works with and whose work it builds on. Please take problems with this project to this repository's
issues, not to them.

## Licence

Copyright (C) 2026 Chris Chatham.

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero
General Public License, version 3, as published by the Free Software Foundation. It is distributed in the
hope that it will be useful, but WITHOUT ANY WARRANTY; see [LICENSE](LICENSE). The documents in `docs/` are
covered by the same licence. This is the licence of the Neptune Groovebox repository, which this one
shares tools and documents with.

The FM-1 firmware fork is a separate work in its own repository, under GPL-3.0-only like JIANT. Novation's
firmware and documentation are not part of this repository and are not covered by this licence.
