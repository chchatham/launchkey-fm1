---
task: Launchkey MK4 as MIDI controller for M-Vave JIANT FM
test_command: "python tools/probe_fm1.py"
---

# Task: LaunchkeyFM1

## What This Is
Use a Novation Launchkey Mini 25 MK4 as a dedicated standalone MIDI controller for the
M-Vave JIANT FM synthesizer. The pads store chord/strum/rhythm combinations for playability.
The Launchkey connects directly to the FM-1's USB HOST port — no Mac in the signal path.

## Architecture
**Standalone firmware patches** to the stock Launchkey firmware. ARM Thumb assembly patches
injected into dead code regions (same technique as Neptune project). The Mac is used ONLY
for development (flashing firmware, monitoring MIDI during verification).

## Success Criteria

### Phase 0: Research & Design
1. [x] Catalog JIANT FM MIDI implementation (CCs, program changes, NRPN)
2. [x] Decide architecture: standalone firmware patches (no Mac in signal path)

### Phase 1: Verify MIDI Communication (on Mac)
1. [x] Build probe_fm1.py to send test messages to FM-1
2. [x] Verify FM-1 receives CCs, notes, program changes on expected channels
3. [x] Document exact MIDI behavior for firmware patch targets

### Phase 2: Firmware Patches for FM-1 Compatibility
1. [x] Adapt Neptune's build_neptune_fw.py → build_fm1_fw.py
2. [x] Encoder CC remap patch (CC 21-28 → CC 16-23 for engine params) — rewritten iteration 5
3. [x] Feature defaults patch (aftertouch, clock, channel)
4. [x] Port routing: not needed — measured: stand-alone encoders already send on the MIDI port (cable 0), ch 1. Patch removed
5. [x] Debug SysEx handler included (Neptune's dbg.S: peek/poke/call from Mac)
6. [x] Firmware built: firmware/fm1-fw-FM1.syx (371 bytes differ from stock, crc32 0xd24de622; iteration-5 rewrite)
7. [x] Flashed (hybrid HY1 = Neptune NPF + FM-1 functions) and verified via debug SysEx
8. [x] Encoder CCs confirmed (simulated turns) and FM-1 responds (CC 7 sweep measured on FM-1 USB audio)

### Phase 3: Encoder Page Banking
1. [x] Bank state machine firmware patch (3 banks × 8 encoders = 24 params)
2. [x] Bank buttons (Up/Down) cycle through ENGINE / ENV+FILTER / FX+MIX
3. [x] All 24 mapping words verified per bank; encoders 1/8 sends checked in every bank; CC 7 heard on FM-1 (the other 23 not individually listened to)

### Phase 4: Launchkey screens (REPLANNED 2026-11-29: drawn by JIANT on the FM-1, not by Launchkey firmware)
1. [x] JIANT fork hosts the Launchkey: connect sequence, encoders on page pairs, screens drawn by the FM-1
2. [x] Views: ENGINE, ENV+FILTER, SENDS+PLAY, LFO, MOD+MACROS, FM LEVELS, FM RATIOS, PADS
3. [x] Verified on the real FM-1 + Launchkey through the Mac tunnel (not yet over the direct USB host link)

### Phase 5: Pads (in the JIANT fork)
1. [x] Drum pads with per-sound pressure responses and rolls (measured on the FM-1's audio)
2. [x] Chord pads: scale chords, capture (keys + pad held 1 s), strum by hit strength, pressure modes
3. [x] Captured chords kept in the FM-1's flash (one set per track)
4. [ ] Thresholds and feel tuned by hand (simulator-tuned so far)

### Phase 6: Overlay, manual, polish
1. [x] Overlay for FM-1 use: a second overlay (user's choice), `docs/overlay/` (fit and wording not yet checked by the user)
2. [x] Manual: `docs/manual/manual.html` + PDF
3. [x] Every Launchkey button assigned (Play, Record, Up/Down, >, Settings, Arp, Scale, Shift / Func with knobs and pads)
5. [x] EXPAND view: first six built-in engine constants freed (drum FM ratio, sweep, drive, noise Q; FM mod detune; ANALOG drive)
6. [x] Tunnel through the Mac, auto-started, with crackle-free FM-1 audio on the Mac's output
7. [x] Launchkey input keeps the FM-1 awake; idle show on the pads; continuous pressure rainbow (HY3)
4. [x] Fork identifies itself: "JIANT V10.8.73-LK" (fork 6fe1018, installed; INFO reply read back)

### Added 2026-11-29 (user requests during the direct-link test)
1. [x] Launchkey shows status text stand-alone: HY6, after the first press (camera-confirmed). At power-on: NOT to be built (user, 2026-11-29: leave it at first press; no main-loop hook)
2. [x] Fork c333b61 installed (menu OCT redraw fix, HOST flag off VELOCITY's byte, host readout)
4. [x] HOST can never lock the Mac out: fork a368924 installed; set HOST with the Mac attached, back by itself in 7 s (fm1_host_escape.py)
3. [x] Direct link works (user, 2026-12-03): AuviPal 2-in-1 micro-USB OTG + power adapter between FM-1 and Launchkey. "Worked like a charm"
5. [x] Flashing without the Mac: decided NOT to build (user, 2026-12-03). The MacBook stays the way to flash both devices

### Published (2026-12-03)
1. [x] https://github.com/chchatham/launchkey-fm1 (this project, AGPL-3.0) and https://github.com/chchatham/JIANT-launchkey
   (the JIANT fork, GPL-3.0-only), both public, with credits to JIANT, Felucca and Novation; no Novation material

### Final: Standalone Test (needs the user and the AuviPal power-injecting OTG adapter)
1. [x] Everything verifiable from the Mac passes (tunnel runs, simulation tests, JIANT's own tests)
2. [x] FM-1 hosts the Launchkey directly (AuviPal adapter; user-confirmed 2026-12-03)
5. [ ] HOST remembered at power-on, crackle on the FM-1's own output, screens/lights/pads on the direct link: not individually reported (hands-on-test part G steps 3-4)
3. [ ] Audio CPU load checked on the FM-1
4. [ ] User plays it: work through `docs/hands-on-test.md`

### Rainy day
- True per-note pad pressure for chords (JIANT's matrix is per track)
- Rolls and RHYTHM locked to the sequencer's grid (free-running from the press now)
- More "across" views: track mixer, modulation-sequence steps, macros as a performance row, strip routing
- Better names for captured chords (inversions, extensions)
- Bring Bluetooth back as a build option; follow upstream JIANT releases (flash sector 0xD6000 may be claimed)
- Back up the FM-1's projects before further flashing
- Neptune app: follow the Mac's default output device (sibling project bug)

## Environment
- **Controller:** Novation Launchkey Mini 25 MK4
- **Synth:** M-Vave JIANT FM (open-source firmware from https://github.com/juanjiant-bit/JIANT)
- **Host:** macOS (development only, never in signal path)
- **Sibling project:** `../NeptuneSoftSynth/` — Neptune Groovebox, same Launchkey hardware
- **Firmware docs:** `docs/launchkey-mk4-firmware-map.md`, `docs/launchkey-mk4-firmware-rules.md`

## Current Focus
**Waiting on the user's hands-on test** (`docs/hands-on-test.md`, parts A-H). Installed: Launchkey HY6 (white-topped
pressure rainbow, stand-alone status screen on first press), FM-1 fork 9d86d80 (USB row HOST, falls back to a device
by itself on the Mac), Mac tunnel service. The direct link works with the AuviPal adapter (user, 2026-12-03).
Next: ask what the user saw on the direct link (part G steps 3-4), then fix what the test finds (pressure thresholds
first), the next EXPAND batch the user picks, the FM-1 CPU load check. Still unanswered: did PANEL A/B fix the white
FM-1 background. Flashing stays on the Mac. Ask before any flash of either device in a new session.
