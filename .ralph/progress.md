# Progress
# Updated by each iteration. Read this to know where you are.

## Last Updated
2026-11-29 — end of the long session (wrap). READ "CURRENT STATE" BELOW FIRST; everything under it is the
chronological record, oldest first, and its early STATUS headings are superseded.

## CURRENT STATE (2026-11-29, wrap; UPDATED at the file's end: Launchkey now HY4, FM-1 now fork 6fe1018)
**What runs where**
- Launchkey: hybrid firmware **HY3** (Neptune NPF + FM-1 standalone code + continuous pressure rainbow). Flashed by
  Claude on the user's word; `verify_patches.py --trigger` and `test_hybrid.py` pass. Colours NOT yet seen (the camera
  no longer sees the Launchkey).
- FM-1: JIANT fork **bc38fac** (`external/JIANT-v10.8.73`, branch `launchkey-host-out`, local commits only; package
  `external/flash/felucca-lk-bc38fac.fwsc`; rollback `external/published/felucca-V10.8.73-dfe77f4.fwsc`).
- Mac: LaunchAgent `com.launchkeyfm1.tunnel` (installed copy in ~/Library/Application Support/LaunchkeyFM1). With both
  devices plugged in it relays Launchkey <-> FM-1 and plays the FM-1's USB audio through the default output
  (`fm1audio`, drift-compensated aggregate device). `tools/tunnel/tunnel.sh pause|resume|status|install|uninstall`.
  Also running: Colima VM (for the JIANT build).

**What the fork does** (all in `firmware/src/lk_host.c`, `lk_draw.h`; details in the sections below and in
`docs/manual/manual.html`): hosts the Launchkey (or takes it through the tunnel), draws its screen, 5 page pairs +
FM LEVELS / FM RATIOS + PADS + EXPAND views, drum pads with per-sound pressure ways and rolls, chord pads (scale
chords, capture, strum, pressure modes, stored in flash), every Launchkey button assigned, keeps the FM-1 awake, idle
show on the pads, HOST remembered, USB audio level fixed while tunnelled, Bluetooth removed for room.

**Verified on real hardware through the tunnel**: screens, encoders, views, drum + chord pads, capture / reset,
pressure responses and EXPAND controls (measured on the FM-1's audio), Up/Down, >, Settings, Scale, audio through the
Mac (crackle-free after the fm1audio rewrite, 2-minute soak).

**NOT verified (needs the user)**: see `docs/hands-on-test.md`. In short: direct USB host link through a powered hub
and HOST remembered; audio on the FM-1's own output and its CPU load; pressure feel and thresholds by hand; HY3's
colours; Play / Record / Arp / Shift / Func combos on hardware; wake + idle show; overlay fit; audio delay.

**Next when the user reports back**: fix what the hands-on list turns up (thresholds first), then the user's pick
from the EXPAND / Neptune idea menu (my recommendation: ANALOG filter self-oscillation, unison stereo spread,
pressure range on any knob), then the hub test.

## STATUS: hybrid HY1 is FLASHED and RUNNING (2026-11-29); both hosts verified on the Mac
The Launchkey runs HY1 (USB tag HY1). Flashed by the user with `./tools/flash_hybrid.sh` (Claude's own
flash command is blocked by the permission classifier; the user runs flashes).

### Measured on HY1 (hands-free: firmware input simulation, camera, FM-1 USB audio)
- `verify_patches.py --trigger`: all checks pass (fm1_init ran without fault; features 0x64/0x6C/0x6E =
  0/2/0; mapping words correct for all 8 encoders in all 3 banks).
- `test_hybrid.py`: 7/7. Simulated Up/Down through the real press list switch banks both ways; encoders
  1 and 8 send the bank's CCs on channel 1, MIDI port; nothing on the DAW port.
- Stand-alone, Up and Down send no MIDI of their own.
- FM-1 closed loop (`tools/closedloop/fm1_level_sweep.py`): bank 2, simulated turns of encoder 5 swept
  CC 7 127→0→127, forwarded to the FM-1; chord RMS on the FM-1's USB audio 0.132 → 0.000 → 0.131.
- Neptune app running (DAW mode): encoder words class 0xE5 with stock numbers, FM1 state unchanged;
  encoders `BF 55-5C` relative on the DAW port; Up/Down `B0 6A/6B`; Settings/Arp/Scale `B0 6C/6D/6E`;
  pad = note + poly aftertouch; display-ready replies; OLED shows the app's page (camera). No fault on
  pad pressure with the chord callbacks stubbed.
- Quitting the app returns the Launchkey to stand-alone (class 0x10) with no reboot; the next press
  re-applies the bank.
- NOT confirmed: sound from the Neptune app. Simulated pad/key presses produced nothing the microphone
  could hear (the mic does hear the Mac speakers: Glass.aiff = 0.03 RMS). The notes did reach the app's
  ports. Simulated Arp/Scale/Settings taps had left the app on its ARP page. Needs the user's ears or a
  known app state.
- How to capture audio: FM-1 = `sox -t coreaudio "FM-1"` (digital, exact). The built-in mic does not
  hear the FM-1. Start recording BEFORE the note-on (the test patch decays fast).
- Side effects left behind: FM-1 track 1 LEVEL (CC 7) is at 127 (original value unknown). The Neptune
  app received simulated encoder/button/pad input during its test.

### Next
1. User: check Neptune by ear/hand on HY1. 2. Final stand-alone test: Launchkey → FM-1 USB HOST directly
(guardrail: only when everything on the Mac is verified). Unknown there: whether the FM-1 host enumerates
the Launchkey and reads cable 0. 3. Phase 4 (OLED) needs the display lock made conditional on host.

## Hybrid build HY1 — details (user approved losing the stock chord pad mode, 2026-11-29)
- `patches/hybrid.S` (236 B at file 0x400, in the freed Chord Map index table), `patches/hybrid.ld`,
  `tools/build_hybrid_fw.py` → `firmware/hybrid-fw-HY1.syx` (238 bytes differ from NPF, crc32 0x5f807898).
- Base is the NPF image. Changes vs NPF: USB tag; code at 0x400; `bx lr` at 0x1CA34 / 0x1CA9C / 0x1CAD8
  (Chord Map pad press / pressure / release); press stub 0x1A6DC → `hyb_press`, which runs the FM-1 part
  and continues into Neptune's `btn_press`. The build asserts nothing else differs and that no no-touch
  region differs from NPF.
- FM-1 part runs only while encoder 1's mapping word has class 0x10 (no DAW mode). With the Neptune
  app connected it does nothing.
- **Three** callbacks read the chord table, not two: the pressure callback 0x1CA9C → 0x1E3DC → 0x1E054
  reads it on every aftertouch event of pads 0-3 / 8-11, with no ownership check, on NPF today.
- Proof (tools/fwspace/reach.py on NPF vs HY1): the table readers 0x1E1EA and 0x1E05E are reached in
  NPF and not in HY1; the only branch into 0x400-0x6600 is from 0x1A6DC; the only data reference from
  reached code into the table range is hybrid.S's own bank table.
- Tools now target the hybrid: `fm1_config.py` (tag HY1, symbols from hybrid.elf), `verify_patches.py`,
  `deploy.sh`, new `tools/test_hybrid.py` (hands-free: simulated Up/Down + encoder turns, checks CCs per bank).
  `test_hybrid.py` has never run (needs HY1 on the device).
- The FM1-only build (`fm1_init.S`, `build_fm1_fw.py`, `fm1-fw-FM1.syx`) is superseded; do not flash it.

### Test plan once flashed (Neptune app closed first)
1. Flash counts only with acks + `73 7F 7F 7F` + USB tag HY1. Rollback: flash `neptune-fw-NPF.syx`.
2. Stand-alone: `verify_patches.py --trigger`, `test_hybrid.py`, then `test_hybrid.py --forward` with a
   note held on the FM-1 (send from Mac) and the microphone listening for the parameter change.
3. Neptune: start the app; check encoders send `BF 55-5C` on the DAW port, FM1 state word unchanged,
   pads/aftertouch/rainbow (camera), sound on a simulated pad press (microphone), display frames (camera).
4. Unknown until tested: what Up/Down do in stock stand-alone mode besides our bank switch; first-press
   `set_feature` call (a fault there resets the device after boot; reflash stays possible).

## What Exists Right Now
- `docs/launchkey-mk4-firmware-map.md` — Launchkey MK4 firmware memory map
- `docs/launchkey-mk4-firmware-rules.md` — firmware modification rules
- `docs/launchkey-mk4-firmware-update-format.md` — firmware update SysEx format
- `docs/launchkey-mk4-control-map.md` — Launchkey MIDI control map
- `docs/jiant-fm-reference.md` — JIANT FM overview and GitHub link
- `docs/jiant-fm-midi-catalog.md` — full JIANT FM MIDI implementation catalog
- **`patches/fm1_init.S`** — ARM Thumb assembly: boot init, encoder remap, bank switching, data
- **`patches/fm1_init.ld`** — linker script (.press 0x08031020, .init 0x08022794, .init2 0x0802280C)
- **`patches/build.sh`** — assembles patches to press.bin (48B), init.bin (84B), init2.bin (80B)
- **`tools/fm1_config.py`** — shared module (bank CCs, address constants, port finder, message formatter)
- **`tools/build_fm1_fw.py`** — builds patched firmware .syx from stock + patches + debug SysEx
- **`tools/probe_fm1.py`** — sends test CCs/notes to FM-1 from Mac
- **`tools/monitor_lk.py`** — monitors Launchkey MIDI output (both ports)
- **`tools/verify_fw.py`** — monitors encoder CCs, compares to expected, forwards to FM-1
- **`tools/verify_patches.py`** — verifies patches via debug SysEx (peek at RAM, test banking)
- **`tools/deploy.sh`** — full pipeline: assemble → build → flash → verify → test
- **`firmware/fm1-fw-FM1.syx`** — built firmware (371 bytes differ from stock, crc32 0xd24de622) — NOT flashed
- **`firmware/fm1-fw-FM1.bin`** — raw binary
- `.venv/` — Python virtual environment with mido + python-rtmidi

## What Changed in Iteration 5 (pre-flash review, 2026-11-29)
The 381-byte build from iterations 3-4 was never flashed. Checked against the stock disassembly
and the running NPF device (read-only peeks + firmware input simulation), it had these faults:
1. **Overwrote a live callback.** init.bin (180 B at file 0x1A794) ran through 0x1A808, the `43 01`
   prompt refresh callback that stock registers at boot (0x1A896). Neptune stubs 0x1A808 / 0x1A862 /
   0x1A8CC / 0x1A974 to `bx lr`; FM1 did not. Possible fault at boot = not recoverable remotely.
2. **`set_feature` linked at 0x0800EC88** (file offset used as VMA; that address is data). Real
   address 0x08016C88. Also the argument was a 4-byte value; stock passes `{value, flags}` (8 bytes), r3 = report.
3. **`fm1_state` was in flash** (.init section), so the boot flag and bank index could never change.
4. **Wrong mapping-word address and format.** Encoders are ids 0x38-0x3F: words at 0x20008250, not
   0x200082B0 (ids 0x50-0x57). Stand-alone the words are 0x201000cc (class 0x10), not 0x2000E4cc.
5. **Port redirect did nothing.** With [0x2000EE24+0x1C] poked to the MIDI list, DAW-mode traffic
   still left on the DAW port. And it is not needed: see measurements. Removed.

### Measured on the device (NPF, no host app = stand-alone mode, simulated encoder turns)
- Encoders send **absolute CC 21-28 on channel 1 of the MIDI port** (`B0 15 xx` … `B0 1C xx`).
- Poking 0x20008250 = 0x20100010 made encoder 1 send `B0 10 xx`; 0x2000826C = 0x20100069 made
  encoder 8 send `B0 69 xx`. So the remap mechanism works with no port patch.
- Prompt state block 0x2000F3AC..BB reads zero (free RAM for fm1 state at +4).
- With the Neptune app connected (DAW mode) the encoders are relative `BF 55-5C` on the DAW port.

### Rewritten
- `patches/fm1_init.S`, `fm1_init.ld`, `build.sh`: three sections inside the caves Neptune uses
  (.press 48/50 B at 0x29020, .init 84/116 B at 0x1A794, .init2 80/86 B at 0x1A80C). State in RAM
  at 0x2000F3B0. Remap keeps the class bits and replaces the CC number; runs on every press.
- `tools/build_fm1_fw.py`: the four Neptune callback stubs (stock bytes checked), cave-bound asserts.
- `tools/fm1_config.py`: correct addresses; function addresses come from the ELF (`fm1_symbol`);
  `running_build_tag()`.
- `tools/verify_patches.py`: refuses unless USB tag is FM1; checks features + state instead of port routing.
- `tools/deploy.sh`: refuses while Neptune Groovebox runs; waits 12 s; checks USB tag before verifying.
- Result: `firmware/fm1-fw-FM1.syx`, 371 bytes differ from stock, crc32 0xd24de622. Every changed
  byte lies inside a region NPF also changes or reuses (checked by script).

### Not verified (needs the flash)
- `fm1_init` → `set_feature` (convention copied from stock 0xD9F6; a fault here happens on the first
  press, after boot, so the device still boots and can be reflashed).
- Up/Down bank switching on the real press list; whether the layout engine rewrites the encoder
  words at other times (the remap re-applies on every press).
- Absolute encoder values are per encoder, not per bank: after a bank switch the first turn jumps.

## Hybrid FM1 + Neptune firmware: space search (iteration 5, offline analysis, nothing flashed)
User direction (2026-11-29): aim for ONE hybrid image serving both hosts; never use or plan around the
no-touch regions (see guardrails); no home-built emulator unless strictly needed; closed-loop tests can
use the Mac camera (Launchkey on a stand) and microphone.

Host detection for the hybrid: Neptune app = DAW mode (encoder words class 0xE5); FM-1 host = no DAW
mode (class 0x10). FM1 code must act only on class 0x10. The current FM1-only build does not check this.

Findings (tools in `tools/fwspace/`):
- The linker left no unreferenced code: the largest unreached code-like fragments are 24-126 B.
- UI string table 0x26994-0x271F6 (2.1 KB) has no per-string pointers (indexed some other way, not yet
  found). NOT safe to reuse until the lookup is understood.
- Font: glyphs ~0x6600-0x7B94, metrics 0x25F94-0x26B00 (read from display code 0xA330-0xA5B0). Keep:
  FM1 Phase 4 wants firmware text on the OLED.
- **Chord Map index table: file 0x200-0x6600, 25,600 B contiguous** = 3200 entries {u32 count, u32 ptr}.
  Its only reference is the literal at 0x1E488, used by 0x1DF2C, which only stores a pointer into the
  table at chord state 0x2000E840+0x18. The pointer is read in two places: 0x1E1EA (in 0x1E1A4) and
  0x1E05E (in 0x1E054). Those are reachable only from two callbacks of the pad module at 0x1C5E8-0x1CED8:
  pad press 0x1CA34 (pointer stored at 0x1CECC; checks owned_by(pad, module 7) first) and pad release
  0x1CAD8 (pointer at 0x1CED4). Stub both to `bx lr` (the pattern Neptune uses for the 43 01 prompt)
  and the table has no reader left.
- The chord interval bytes themselves are scattered and shared with other data; leave them alone.
- 0x1F0-0x1FF is the version header (read by 0xEE3C, 0x95B6 and the SysEx version reply at 0x2917A); leave it.

Proof status for using 0x200-0x6600:
1. DONE — header readers: 0x95B6 reads 0x1F0..0x1FB; 0xEE3C copies 20 bytes (0x1F0..0x203), so the
   first table word IS read by version reporting. Leave 0x200-0x3FF alone; usable space starts at 0x400
   (25,088 B to 0x6600).
2. DONE — the five module callbacks are loaded at 0x1CBAE-0x1CBDA (fn 0x1CBA8, run at boot from 0xE5FC)
   and registered; press/pressure/release = 0x1CA34 / 0x1CA9C / 0x1CAD8 go in as one triple through
   0xDFEC. Press: ids 0-3 and 8-11 only, then owned_by(pad, 7), then 0x1E1A4. Release: NO ownership
   check; 0x1E416 runs the table reader when the released index equals state+8. So the table can be
   read today on a plain pad release. Both callbacks must be stubbed (`bx lr` at 0x1CA34 and 0x1CAD8);
   after that reach.pkl shows no path to 0x1E1A4 / 0x1E160 / 0x1E3D2 / 0x1E054 / 0x1E154 / 0x1E416.
3. DONE — user OK to lose the stock chord pad mode (module 7 identity still inferred, not measured).
4. ACCEPTED — NPF already runs with bytes changed across the image; no reference to the table range other than the ones listed.
5. DONE — pressure callback 0x1CA9C DOES read it (stubbed too); 0x1CA0E only stores the pointer; 0x1CB82 does not.

## What the Firmware Does (FM1 build, 371 bytes patched, not yet run on hardware)
1. **First press after boot:** feature defaults (keys channel 1, poly aftertouch, MIDI clock off)
2. **Every press:** encoder mapping words get the current bank's CC numbers (bank 0 = CC 16-23)
3. **Up / Down:** next / previous bank (ENGINE / ENV+FILTER / FX+MIX), state in RAM
4. **Debug SysEx:** Neptune's peek/poke/call handler (unchanged blobs)
5. **Stock mods (as Neptune):** auto-confirm update, no Settings/Arp/Scale, display lock, no pop-ups, no Shift layer

## Code Layout (file offsets)
- `0x29020` (48B of 50) — `43 01` handler disabled + fm1_press
- `0x1A794` (84B of 116) — fm1_init, setf, fm1_bank
- `0x1A80C` (80B of 86) — remap_encoders + bank_ccs table
- `0x1A808`, `0x1A862`, `0x1A8CC`, `0x1A974` — prompt callbacks stubbed to `bx lr` (as Neptune)
- `0x29052` (40B), `0x29866` (88B) — debug SysEx (from Neptune, unchanged)

## Implementation Status
- Phase 1: done.
- Phase 2: patch rewritten and built. **Not flashed.** Port-routing patch removed (measured unnecessary and ineffective).
- Phase 3: bank code rewritten, state in RAM. Needs hardware verification.
- Phase 4-6: not started.

## Current Focus
**Hybrid build.** Finish the four proofs above, then design the hybrid: NPF bytes unchanged everywhere NPF patches, FM1 code in the freed chord index table, active only when the encoder class is 0x10. The FM1-only build below is built but should not be flashed if the hybrid replaces it.

Then:
1. `./tools/deploy.sh` (assemble → build → flash → 12 s wait → tag check → `verify_patches.py --trigger` → `verify_fw.py --forward`)
   - The device runs NPF (auto-confirm), so the flash is hands-free. Do not touch any control during the 3 s prompt.
   - A flash counts only with per-packet acks + final `73 7F 7F 7F` + USB tag `FM1` (`ioreg -l -w0 | grep kUSBString`).
2. Rollback if needed: `python ../NeptuneSoftSynth/tools/flash_confirmed.py ../NeptuneSoftSynth/firmware/neptune-fw-NPF.syx --wait 16 --retries 3`
3. After FM1 is running the Neptune app will not work with the Launchkey until NPF is flashed back.

## Key Technical Details
- **VMA = file offset + 0x08008000**, for stock functions too (the map lists file offsets).
- **Debug protocol:** MIDI port, Thumb bit (addr | 1), 5-byte 7-bit encoding. PEEK32 0x08012191 (file 0xA190), POKE32 0x08008197.
- **Encoder mapping words:** 0x20008170 + 4·id → 0x20008250 for encoders 0x38-0x3F. Stand-alone: 0x201000cc.
- **FM1 state:** 0x2000F3B0 byte 0 = init done, byte 1 = bank.
- **set_feature:** 0x08016C88 (class 0xD0, cc, &{value, flags=0}, r3 = 0 no host report). NV values at 0x2000DD8C + cc.
- **Input simulation:** `0x13660(on)`, `0x1362E(id, raw)`; encoder raw = quadrature phase 0-3 (0,1,3,2 = one direction).
- Scratch tools used this iteration (not kept): encoder simulation logger; logic is in progress notes above.

## Known Issues
- **Init runs on first press, not power-on.** Until a control is pressed the encoders send CC 21-28.
- **FM-1 USB HOST is experimental** and may read only cable 0; encoders, keys and strips already use cable 0 (MIDI port).
- **Bank indicator not on OLED yet** (Phase 4).
- **No git repo initialized.**
- **Both projects share one Launchkey.** FM1 and NPF cannot run at once (see guardrails).

## Decisions Made (Do Not Revisit)
- Architecture: standalone firmware patches. No Mac in signal path.
- Port routing patch: REMOVED in iteration 5 on measurement (encoders already use the MIDI port stand-alone; the pointer overwrite redirected nothing).
- Build system: Python build script imports mk4_syx_tool from Neptune sibling project.
- Debug SysEx: Neptune's proven implementation, used for pre-disconnect verification.
- Verify everything on Mac before asking user to disconnect.
- Shared config: `tools/fm1_config.py` is the single source of truth for Python tooling constants.

## Neptune "no sound" in the HY1 closed-loop test — diagnosed 2026-11-29 (not a firmware problem)
- Mac default output was MacBook Pro Speakers; Neptune's log says `[Audio] MacBook Pro Speakers` and
  `pmset -g assertions` shows its IO on BuiltInSpeakerDevice; the mic hears a control tone on that device
  (RMS 0.064). So output routing was fine during the test.
- The silence was the test: Neptune's log shows simulated id 0x8C ("key") and 0x08 (pad 9) and Play 0x48
  produced nothing in the app; pad 0 arrived as TopPad 0 (note 96), which makes no sound on the current
  page. Key simulation ids are unknown. Sound on HY1 still needs the user's hands.
- SIM_ENABLE on/off with the app running sends encoder 1/5/6 +1 ticks and pitch bend -8192 then 0 to the app.
- Separate real Neptune bug (measured): the app never follows a change of the Mac's default output while
  its device still exists (default switched to the Bluetooth adapter and back; app stayed on speakers).
  Cause: main.cpp:800-808 `setAudioDeviceSetup(setup, true)` pins the device; JUCE only re-picks when the
  device disappears. Not fixed (sibling project; ask first). Start Neptune with stdout to a file to see
  the `[Audio] <device>` line.

## HY1 DEFECT FOUND, HY2 BUILT (2026-11-29) — HY2 NOT YET FLASHED (user runs ./tools/flash_hybrid.sh)
- HY1's bare `bx lr` stubs at 0x1CA34 / 0x1CA9C / 0x1CAD8 were wrong. Those callbacks are called for every
  control in every mode; the press one must return 0 ("not mine", stock returns 0 / 2). `bx lr` returned the
  control id, so on HY1 only id 0 (pad 1) and the press-listener buttons (Up, Down, Settings, Arp, Scale)
  work: pads 2-16, Play, Record and ALL KEYS send nothing (measured with simulation: raw reading registers,
  no MIDI). The stock release callback also does general work (0x1C614(), 0x1066A(id)) that HY1 skipped.
- HY2: press and pressure -> `movs r0,#0; bx lr`; release keeps stock code with only `bl 0x1E416` (chord
  player, reaches table reader 0x1E05E) replaced by nop.w at 0x1CB12. 244 bytes differ from NPF, crc32
  0x26237bbf. reach.py on HY2: readers 0x1E1EA / 0x1E05E / 0x1E416 / 0x1E3DC unreached, only branch into
  the table range is from 0x1A6DC. Tools default to tag HY2.
- After flashing: tools/closedloop/padprobe.py with the Neptune app running must show notes for pads
  0x07/0x08/0x0F, Play 0x48 and key 0x8C; then mic test for sound; then repeat verify_patches.py --trigger
  and test_hybrid.py stand-alone, plus a simulated key stand-alone (note on MIDI port ch 1).
- Earlier "HY1 passes every Neptune MIDI check" was wrong: only pad 1 was pressed in that test.

## STATUS 2026-11-29 (latest): HY2 FLASHED AND VERIFIED on both hosts — supersedes every HY1 status above
- Flash run by Claude with the user's explicit go-ahead for this flash (user away): 6038 acks, `73 7F 7F 7F`, tag HY2.
- Stand-alone: verify_patches --trigger all pass; test_hybrid 7/7; pads 0x00/0x07/0x08/0x0F send notes (ch 10,
  40/51/36/47); Play sends Start / Stop; Record CC 117 ch 16; keys send notes ch 1.
- FM-1 with NO Mac in the signal path: the Launchkey's DIN MIDI out is cabled to the FM-1's MIDI in (user).
  Simulated keys C-E-G -> FM-1 USB audio RMS 0.000 -> 0.083 (tools/closedloop/sa_key.py).
- Neptune: all four probed pads reach the app (TopPad 0/7, BotPad 0/7); keys reach it; mic 0.0005 -> 0.132
  with a chord held (tools/closedloop/nep_hy2.py). Sound on the hybrid is CONFIRMED.
- With the DIN cable in, keys played for Neptune also sound the FM-1 (FM-1 USB audio 0.074 during the Neptune test).
- Side effects on the FM-1 via DIN: switching simulation on/off sends CC 17/21/22 small values and pitch bend;
  test_hybrid sent CC 16,23,73,74,91,1. Its patch on track 1 is altered.
- Next: user plays both by hand; then the direct Launchkey USB -> FM-1 USB HOST test (still the open unknown).
- Encoder CCs also reach the FM-1 over the DIN cable with nothing forwarded by the Mac: bank 2 encoder 5
  (CC 7) swept 127 -> 0 -> 127, FM-1 chord RMS 0.127 -> 0.000 -> 0.127 (tools/closedloop/din_sweep.py).
  So the cable route is a complete stand-alone path (keys + encoders); USB host would add only a return
  path FM-1 -> Launchkey and possibly power. LEVEL left at 127.
- Measured 2026-11-29 on HY2 stand-alone: pads send notes + poly aftertouch on channel 10; the FM-1 stays silent
  (JIANT default ROUTE ignores ch 7-16) and JIANT ignores poly aftertouch entirely (catalog 3c; channel AT is a
  MOD source). So feature 0x6C = poly is useless for the FM-1 as is: pads need notes on a track channel and
  pressure as channel AT (or CC 1 / 11). Not built.
- Stand-alone screen is BLANK: display manager flag2 (layer 0) = 0 and the NPF display lock draws only layer 0.
  The camera cannot read the OLED (washed out); use the display manager flags / tools oled_dump instead.
- JIANT sends panel-knob NRPNs only over USB/BT (MIDI OUT = ALL), never TRS: a USB link is the only way the
  Launchkey could learn FM-1 state. Display design proposals given to the user; awaiting their choices.

## NEW DIRECTION 2026-11-29 (user): direct USB, JIANT-driven Launchkey screens, per-pad aftertouch
User decisions are in memory `fm1-display-and-usb-decisions`. Findings from reading JIANT's source
(cloned to `external/JIANT` = public main, v0.9.18 line, NO USB host / Bluetooth code; worktree
`external/JIANT-v10.7.23` = commit 841f7dd, the source of the published V10.7.23, which has them):
- JIANT USB HOST exists (MENU > SYSTEM > USB > HOST, experimental, never saved, off at every power-on):
  `firmware/src/usb_host.c`, 519 lines. INPUT ONLY: nothing is ever sent to the keyboard, though
  `uh_parse_midi` already finds the OUT endpoint. Accepts channel messages + clock on any cable, drops SysEx.
  The FM-1 does NOT power the port: a powered hub (or powered Y cable) is required. Full-speed only; the
  Launchkey is full speed (ioreg Device Speed 1). While HOST is on the FM-1 has no USB link to the Mac.
- "The app slot is full": host code lives in the Bluetooth flash segment. Space in JIANT is tight.
- Build needs Docker + JieLi pi32v2 toolchain + AC79 SDK (none installed here; no emcc either). Tests and a
  browser emulator exist in the tree (tests/, web/emu).
- Recovery of a bad FM-1 install: chip boot mode WL80UBOOT (4C4A:8057) + installer; needs the user's hands.
- FM-1 bcdDevice 0x0420: a V10.7.12+ build; exact version not read. Newer V10.8.x source: not found publicly.
- Architecture chosen (Claude's call, proposed to user): JIANT is the host and draws; it speaks the same host
  protocol Neptune uses (DAW mode, relative encoders, pad notes + poly pressure, 128x64 bitmap SysEx on the
  DAW port). The hybrid Launchkey firmware then needs no display code. JIANT needs: host OUT, a Launchkey
  driver, a 1-bit page renderer in JIANT's style with Neptune's spatial layout, per-pad pressure handled inside
  JIANT. Nothing of this is built. Waiting on the user for: powered hub, go-ahead to build and flash JIANT.
- 2026-11-29 later: FM-1 runs **JIANT V10.8.73** (read with the editor's read-only INFO query `F0 7D 46 4C 01 F7`).
  Its exact source is public by commit: dfe77f4ecd092810bb314244c1b661f6654dc2f0 (not on any branch; version
  list at juanjiant-bit.github.io/JIANT/firmware/versions.json gives short hashes; resolve via the GitHub API,
  then `git fetch --depth 1 origin <sha>`). Worktree: `external/JIANT-v10.8.73`.
- Build environment set up (all inside `external/`, git-ignored): Colima 0.10.3 + docker CLI via Homebrew
  (Docker Desktop cask failed: needs sudo password), `colima start --vm-type vz --vz-rosetta`; JieLi toolchain
  `external/jieli/toolchain`; SDK `external/fw-AC79_AIoT_SDK`; Python venv `external/venv` (Pillow, fonttools).
  Build: `JIELI_TOOLCHAIN=... AC79_SDK=... PYTHON=external/venv/bin/python ./build.sh` in the worktree, 28 s.
  **My build of dfe77f4 is byte-identical to the published felucca-V10.8.73-dfe77f4.fwsc** (sha256 ceb73d95...).
- SPACE IS THE PROBLEM: app image 584252 of 584336 B (84 B free); Bluetooth segment 73692 B in 18 of 18
  sectors (36 B free); RAM 97256 of 98304 (about 1 KB free). Host OUT + Launchkey driver + renderer will not
  fit without removing something from JIANT or finding other flash. Next step: measure what is removable
  (tools/size_fns.py, build flags) and what the new code needs; do not flash the FM-1.
- User's alternative (2026-11-29): JIANT sends only a tiny screen/state identifier; the Launchkey firmware holds
  the screen layouts. Measured on JIANT V10.8.73 (branch `launchkey-host-out` in `external/JIANT-v10.8.73`, local
  only, UNTESTED ON HARDWARE, never flashed): making host mode transmit costs 32 B in the Bluetooth segment
  (4 B left) + 52 B in the app (32 B left). It reuses the existing `ep1_tx()` (drains midi_out_q / SysEx queue):
  `uh_start_ep` sets txbuf, TXCSR1 = 0x48, TXTYPE (register 24) = 0x20 | out_ep; `uh_poll` calls ep1_tx().
  A fuller setup (TXMAXP, TXINTERVAL, type from descriptor) overflowed the BT segment by 40 B.
  Still needed in JIANT: let the out queue fill in host mode (`midi_out_event_at` tests usb.config) and a state
  beacon (a channel message, NOT SysEx: the Launchkey's SysEx chain is no-touch). Estimated 100+ B to free by
  trimming text. Poly aftertouch in JIANT does not fit this budget.
- Launchkey side still unknown: a hook for incoming channel messages outside the no-touch regions; driving the
  stock text-draw primitives from patch code; display lock made host-dependent.
- User idea (2026-11-29): free space by removing JIANT parts not needed when the Launchkey is the controller.
  Sizes estimated from the V10.8.73 symbol table (attribution by source file is approximate; switching the
  build flags off does not compile at this version, so NOT verified by a real build):
  Bluetooth (BLE stack + glue) ~28 KB code, ~4 KB RAM, lives in the BT segment where host code also lives;
  web editor protocol ~11 KB code, ~7 KB RAM; MIDI CC/NRPN/learn/clock ~2-3 KB code, ~1.5 KB RAM;
  USB device side ~3 KB code, 22 KB RAM (mostly audio buffers). Note-in handling must stay (the Launchkey link
  is still USB-MIDI on the wire). Waiting for the user to say which JIANT features may go. With Bluetooth out,
  the original plan (JIANT draws the Launchkey screens, real per-pad aftertouch) fits again.
- 2026-11-29: USER SAID BLUETOOTH CAN GO. Done on branch `launchkey-host-out` (worktree `external/JIANT-v10.8.73`,
  commits b648253 host transmit prototype, 759efe4 LK_NO_BLE): `firmware/bt/bt_seg.c` builds without the BLE stack
  (stubs keep the app's calls linking; the segment stays because host code, animations and GEN live in it);
  `tools/build.py` radio-in-RAM check skipped when no radio code is linked. Measured: BT segment 35,804 of
  73,728 B (37.9 KB free, was 4 B); app image 72 B free; RAM .data+.bss 95,764 of 98,304; pool spare 12,128 B.
  `FELUCCA_BT=0` is NOT the way (it drops the whole segment and the app overflows).
- JIANT host tests: run in the `jiant-tests` Docker image (`external/Dockerfile.tests`; macOS clang cannot build
  them) with `sh tests/run_tests_lk.sh` (copy of run_tests.sh minus the vel_diag test whose source is missing
  upstream). Baseline dfe77f4 (`external/JIANT-base`) and the fork give the SAME result: 971 ok, 4 FAIL lines in
  "tracks", then motion_test.c fails to compile and the suite stops. No new failures from the fork. The tests
  after motion_test never run in either tree.
- Plan now: back to "JIANT draws the Launchkey screens + per-pad pressure in JIANT" (space allows it). Nothing
  flashed to the FM-1. FM-1 flash needs the user's explicit go-ahead and the powered hub for the USB test.

### JIANT hook map for the Launchkey driver (from a read-only code survey of V10.8.73, 2026-11-29; verify before relying)
- All new code must go in the BT segment: `BTAPP_FN` functions, `BTAPP_RO` constants (string literals inside a
  BTAPP_FN still land in the app image: use BTAPP_RO char arrays). Call only after `bt_hw_seg()`. Keep ISR code in
  the image. RAM: .bss 2.5 KB free, pool ~3.9 KB usable, `mscr` union / `cv_px` borrowable from the main loop.
- Host mode sets `usb.config = 0`: `ota_wire_send` and `midi_out_event_at` refuse to queue. Write an own
  non-blocking feeder into `sx_out_q` (SXQ 64 packets; `sx_busy = 1` during a message); `ep1_tx()` drains it.
- Receive: `uh_poll` (usb_host.c, TIMER5 2 kHz) -> `uh_midi_ok` -> `midi_enqueue(p, 1)`. Divert Launchkey DAW-port
  packets (USB-MIDI cable 1) there into an own ring, or their CCs hit the factory CC map. SysEx in is dropped.
- UI: `ui` struct (ui.c:333), `cur_page()`, `PAGES[]` (params.c:842), `page_desc(pg, slot, &valp)`,
  `track_desc(t, id)->label`, `param_format(d, v, val, &unit)`, `param_turn(d, v, steps)`, `edit_param(slot, steps)`
  (main loop only), engine `trk_engp(TSEL)->name`, 8 engine params `P_E0..P_E7`. FM-1 has 4 value knobs.
  Main loop `fm1_main()` main.c:397-509; `uh_task` is called there.
- Pressure: 0xA0 is dropped in `midi_event` (midi_control.c:488-499); channel AT is per track (`track_t.at`,
  MS_AT in mod.c). Per-voice pressure needs a side array + MS_AT in MS_VMASK + `mod_voice`; `mod_voice` is RAM hot
  code with only ~100 B of headroom, and `midi_event` is pinned in tools/audio_layout.txt (may need FELUCCA_REPIN=1).
- Fonts are 4-bit alpha (AF_S 12 px smallest) drawn into the 16-bit canvas only; no 1-bit path. The retired
  `tools/gen_px_font.py` has a 5x7 1-bit face that can be generated into BTAPP_RO.
- First screen mock-up (design aid, not firmware): `tools/lkscreen/mock.py` -> `docs/mockups/launchkey-screen-draft1.png`
  (run with `external/venv/bin/python`). JIANT's own retired 5x7 face (`tools/gen_px_font.py`), header bar
  "T<n> ENGINE ... page", two rows of four cells (label, value, bar) for encoders 1-4 / 5-8 = P_E0..P_E7, footer for
  pads. Open: 5-character labels need better abbreviations; pad row content. Sent to the user for reaction.
- NEXT (no user needed): write the driver in JIANT (BT segment): cable-1 divert in uh_poll, connect sequence
  (take the exact bytes from Neptune's LaunchkeyController.cpp), encoder turns -> param_turn on P_E0..P_E7,
  1-bit renderer + chunked bitmap SysEx feeder, then per-pad pressure. Test the renderer in a host test first.

## LAUNCHKEY HOST DRIVER WRITTEN IN THE JIANT FORK (2026-11-29, later) — builds, NOT on an FM-1 yet
Fork: `external/JIANT-v10.8.73`, branch `launchkey-host-out`, commit ad087fc (local only). Nothing flashed to the FM-1.
- Files: `firmware/src/lk_host.c` (driver), `lk_draw.h` (1-bit renderer + frame packetizer, no firmware deps),
  `lk_font.h` (generated by `tools/gen_lk_font.py` from gen_px_font.py's glyphs), `tests/lk_draw_test.c`,
  edits in `usb_host.c` (VID/PID read 1235:0141, TX endpoint setup, cable-1 divert, uh_poll + uh_fail moved to the segment).
- Behaviour: on a Launchkey session JIANT sends the Neptune connect sequence (9F 0C 7F, 9F 0B 7F, B6 1D 02, B6 49 00,
  B6 4A 00, B6 1E 02, B6 64 00, B6 6C 02, B6 6E 00, B6 45 7F) on cable 1, then draws the screen (header "T<n> ENGINE" +
  pair name; 2 rows x 4 cells: label, value, bar; turned cell inverted 700 ms). Frame = F0 00 20 29 02 13 09 20 + 1216 B + F7,
  sent 16 events per USB packet from TIMER5 (lk_tx); next frame waits for the ready reply (any cable-1 SysEx end) or 300 ms;
  redraw check every 50 ms, resend every 2 s.
- Encoders: a "pair" = two existing JIANT pages (top row / bottom row), found by first param id + page_visible:
  ENGINE (EDIT 1 + EDIT 2), ENV+FILTER, SENDS+PLAY, LFO (+ LFO DEST). Turn = edit_param via page_over (as ui_layer.c).
  Encoder-bank buttons (CC 51 / 52, cable 1) step through the pairs. Pads: ignored (user: wait for the chord system).
- Build: needed `FELUCCA_REPIN=keep` once (uh_poll left the image; pinned sound code moved by -422..+10 B; layout file
  committed). Now a plain build passes. Segment 38,860 of 73,728 B; image 288 B free; .data+.bss 95,984 of 98,304; pool spare 10,912.
  lk state is in `.bss.lk`, the frame buffer in `.pool.lk` (own sections: globals added to the compiler's merged
  globals shift offsets in unrelated pinned functions and break the layout check).
- Verified: `tests/lk_draw_test` all ok (abbreviations, packing, 409 events / 1225 bytes); JIANT host tests identical to
  baseline (971 ok, same 4 FAIL lines, same early stop); `tools/closedloop/lk_as_fm1.py` on the REAL Launchkey (HY2):
  Mac sent the driver's exact bytes -> ready reply after 50 ms, page buffer equal to the picture 8192/8192 pixels
  (buffer layout: 8 pages x 128 columns, bit 0 top), encoder 1 came back as CC 0x55 ch16 value 65 on the DAW port.
  Render saved: `docs/mockups/launchkey-screen-firmware-render1.png`.
- SDK check: host TX register sequence matches the SDK's usb_h_ep_config / usb_h_ep_write_async (bitcode in
  cpu.a compiled to asm in `external/sdk-dis/usb.s`): TXMAXP, TXCSR 0x48, TXTYPE = 0x20 | ep, count, TXCSR = 1.
- UNPROVEN (needs the FM-1 + powered hub + user go-ahead to flash): host enumeration of the Launchkey, TX on real
  hardware, edit_param from the driver, audio CPU load after the layout move, host mode is still not remembered
  across power-on (not done yet).
- User decisions 2026-11-29: pads wait for the chord system; Launchkey must be NON-REDUNDANT with the FM-1's own
  controls (asked which parameters beyond the 4/8 are worth it; answer given: few hidden ones, the value is breadth).
- NEXT: get the user's pick of pairs / "across" views (6 FM operator levels, 8 drum levels, track mixer, 16 mod-seq
  steps, 4 macros); remember HOST across power-on; per-pad pressure with the chord system; hardware test when the
  user is home (hub + explicit flash go-ahead).

## DRUM PADS ADDED TO THE JIANT DRIVER (2026-11-29, later still) — fork commit after ad087fc, builds, NOT on an FM-1
- User: pads should play drums on drum engines now (chords later); 5-character labels are fine.
- lk_host.c: pad notes (cable 1, ch1, 96-103 top / 112-119 bottom, release = note-on vel 0; measured on the device)
  become notes on the pads' DRUM track: bottom row 36 38 39 42 46 45 37 56 (KICK SNARE CLAP HATC HATO TOM RIM BELL),
  top row 27-34 (KEY MAP EXTENDED's effect hits; CLASSIC: same as bottom). Track = selected if DRUM, else first DRUM
  track when ROUTE is CH1-6; ROUTE SEL: only when the selected track is a DRUM. Pad lights: one palette colour per
  sound, dim on the top row, off when there is no drum track. Pad pressure still ignored.
- Keys: under ROUTE CH1-6 the driver rewrites the Launchkey's channel-1 messages to the selected track's channel
  (changes only when no key is down), so keys follow the FM-1's track while pads stay on drums. MY decision, told to the user.
- Build lesson: comparing with `&ENG_DRUM` in new code resized 53 unrelated functions (layout check fails); the
  engine index (`eng_req % NENGINES == ENGI_DRUM`) does not. `external/szdiff.sh` builds and counts functions whose
  size differs from `external/sz_head.txt` (regenerate that baseline from a good build first). Aim for 0.
- Verified: plain build passes with 0 functions changed in size; `lk_as_fm1.py` extended (pad lights sent, 4 pads tapped). 
- NEXT unchanged, plus: user's answer on which "dynamic" controls to build first (pad pressure as a mod source is my pick).

## PAD PRESSURE + FM OPERATOR VIEWS (2026-11-29, user picked "1, then 4") — fork commit on top of b3199bb, NOT on an FM-1
- Correction to what I told the user earlier: JIANT's AT source is NOT unused. Since V10.6z6 the FM-1's own keys sense
  pressure and feed `t->at` (per track: the hardest held key; seq.c kx_block). New synth sounds get slot 4 = AT -> CUT 20
  by default (ui.c vel_at_route); DRUM tracks get no default route.
- Pad pressure: poly AT on cable 1 (measured: polytouch ch1 note 96-103/112-119) for a HELD pad -> channel aftertouch
  on that pad's track = max over held pads of that track; on release the remaining max is sent. Per TRACK, as JIANT's
  matrix is; per-voice pressure is still open (would need the RAM hot code) and belongs with the chord system.
  Pads only play DRUM tracks so far, so a drum track needs a MOD slot with SRC = AT to hear it.
- Encoder views now: 5 pairs (ENGINE, ENV+FILTER, SENDS+PLAY, LFO, MOD+MACROS) + on FM6 tracks FM LEVELS and FM RATIOS
  (encoders 1-6 = OP1-6 LEVEL or COARSE via fop_write; 7-8 = ALG, FEEDBK). FM views are skipped off FM6 tracks.
  An operator edit makes the patch the track's own (SLOT OWN), as on the FM-1.
- Build: plain build tripped the layout check; FELUCCA_REPIN=keep worked first time; audio code moved -378..+4 B.
  Segment 40,204 of 73,728 B; image 256 B free. `tools/closedloop/lk_pad_at.py` PASS on the real Launchkey.
- NEXT: remember HOST across power-on; hardware session (hub, flash go-ahead, CPU load check); then chord system design.

## PER-SOUND PAD PRESSURE, ROLLS, HOST REMEMBERED (2026-11-29) — fork commit on top of 94ec72f, NOT on an FM-1
- User asked: good pressure defaults per drum pad by sound (roll loudness on snare, distortion on bass/kick, hi-hat
  openness), and to continue host mode.
- `eng_drum.c` DX_PKIND per lane: KICK drive (x1..x7 soft clip, mixed by pressure; `dx_press_drive` in the segment),
  SNARE + CLAP roll, HAT C decay up (opens, dofs +pr/3), HAT O decay down (closes), TOM pitch down up to an octave,
  RIM tone +, BELL morph to patch B. Applied in drum_render per block from `dx_pp[lane]` when `dx_pp_trk` = track + 1.
- `lk_host.c` lk_tick (called from uh_poll, 2 kHz): dx_pp = harder of the lane's two pads, dead zone 24, slew 2/tick;
  rolls: pad held >= 180 ms and pressure > 24 -> note-on every 32nd note (7500/BPM ms, free-running from the press,
  not on the grid), velocity = pressure. Fixed table for now; no screen/UI to change it yet. All values are guesses
  to tune by ear with the user.
- HOST remembered: menu sets favorites.factory[15][13] = 0xA5; main.c applies it at power-on only if boot_clean and
  OCT- is not held (escape: hold OCT- at power-on -> USB device, installer/editor work).
- Build: FELUCCA_REPIN=keep was 4 B over the app slot until the drive loop moved to the segment; REPIN=1 fits but
  scatters the audio code by hundreds of KB — avoid it. Now: image 44 B FREE (tight: new app-image code must go in
  the segment), segment 40,672 of 73,728, audio code moved 0..+196 B. Host tests = baseline (971 ok, same 4 FAIL).
- NEXT: hardware session (powered hub, user's flash go-ahead, CPU load test, tune pressure depths by ear), then the
  chord system design with the user.

## CHORD PAD DESIGN AGREED WITH THE USER (2026-11-29) — spec in docs/chord-pad-design.md, nothing built
Both sources (scale chords + capture); pads follow the selected track; top row = sevenths; style by hit strength,
row sets strum direction; pressure mode configurable per track, default TONE only; capture = hold keys + hold pad 1 s;
storage with FM-1 settings (plan: new object in free flash 0xDA000..0xDBFFF). Open: accidental-capture guard (asked).
NEXT: build it in lk_host.c (segment), then hardware session.

## CHORD PADS BUILT IN THE JIANT FORK (2026-11-29) — builds, simulated, NOT on an FM-1
- User: guarded long-press capture is fine without Func; NO restore-by-long-press (a held pad just plays).
- Built as docs/chord-pad-design.md says. Pads now follow the selected track only (the "first drum track" fallback
  is gone). PADS view added to the bank cycle (also shows drum names on a drum track).
- `tests/lk_host_test.c` (macOS: `cc -w "-D__attribute__(x)=" ...`) simulates lk_rx / lk_tick / lk_pads with stubs:
  19 checks pass; it caught a real bug (RE-STRUM fired on the hit's own pressure).
- Build: plain build passes after one REPIN=keep; audio code moved -96..+32 B; segment 43,812 of 73,728; image 140 B
  free; .data+.bss 96,496 of 98,304.
- Render: docs/mockups/launchkey-pads-view-render1.png.
- NEXT: hardware session (powered hub, flash go-ahead, CPU load, tune by ear). Nothing else is blocked on code.

## FM-1 FLASHED WITH THE FORK; DRIVER VERIFIED ON REAL HARDWARE THROUGH THE TUNNEL (2026-11-29)
- User authorised: build the tunnel AND flash the FM-1 remotely while away. The FM-1 NOW RUNS the fork, commit b5236c8
  (`external/flash/felucca-lk-b5236c8.fwsc`; rollback: `external/published/felucca-V10.8.73-dfe77f4.fwsc`).
  Install: `.venv/bin/python external/JIANT-v10.8.73/tools/fm1_install.py PACKAGE --yes` (worked twice, ~1 min).
  Version string is unchanged ("JIANT V10.8.73"); the fork is told apart by answering the tunnel.
- Recovery facts read from JIANT: two starts in a row that die within 30 s -> the firmware enters the chip's update
  mode (WL80UBOOT, 4C4A:8057) by itself, which the installer can rewrite; OCT- + OCT+ held 5 s does the same by hand.
- Tunnel: `lk_host.c` (lk_tun_frame / lk_tun_poll / lk_tun_task) + `tools/closedloop/lk_tunnel.py` (relay; `--test DIR`,
  `--chords DIR` scripted runs with the Launchkey's simulated input; no args = relay for playing by hand).
  Wire: F0 7D 4C 4B .. (see the script's docstring). `tools/closedloop/fm1_info.py` = identity query.
- Verified on the real FM-1 + real Launchkey (runs in external/tunnel-run1..3, screens in
  docs/mockups/launchkey-screens-from-fm1-tunnel.png): connect messages, pad lights, frames + ready handshake,
  encoder edits redraw, all views, drum pad sound (RMS 0.113), chord pads hard / soft / top row sound, capture
  (HOLD: STORING -> STORED, pad renamed, plays), RESET (SCALE CHORDS BACK), track selection followed.
- Bugs found on hardware and fixed: page lookup matched a GLOBAL page whose G_ id equals a P_ id (SENDS+PLAY showed
  the SLICER); ENGINE view's bottom row was empty on engines without EDIT 2 (now MORE, else FILTER); cell dividers added.
- NOT yet verified: USB host link itself (needs the powered hub), remembered HOST at power-on, audio CPU load,
  strum timing / pressure feel by ear, drum pressure responses and rolls (sim can't vary pressure musically),
  RESTRUM / RHYTHM on hardware.
- Side effects: test encoder turns nudged T1/T2 parameters (MORPH, SNAP, BODY, GLUE, DEC, CUT, RES by 1-2 steps);
  selected track put back to T1; captured chord stored then reset (flash object OBJ_LKPADS written); no backup of the
  FM-1's projects was taken before flashing (the install does not touch them).
- Flash permission: the user's "yes" covered remote flashing while away for this testing; ask again in a new session.

## MEASURED ON THE FM-1 THROUGH THE TUNNEL (2026-11-29, after the user's reminder: camera + mic are available)
FM-1 now runs fork commit 4806184 (`external/flash/felucca-lk-4806184.fwsc`); six installs in all, every one clean.
`lk_tunnel.py --pressure DIR` measures the FM-1's USB audio (envelope / onsets / zero-crossing pitch, no numpy) while
the Launchkey's simulated pads are pressed; final run external/tunnel-run8: RESULT PASS.
- Snare: tap = 1 hit; held + pressed = roll, first re-hit at 180 ms then every ~62 ms (32nds at 120 BPM).
- Kick: first-250-ms RMS 0.20 -> 0.31 pressed (drive). Tom: ~260 Hz -> ~127 Hz pressed (dive).
- Closed hat: a 15 ms tick is over before pressure can lengthen it -> REDESIGNED: pad held >= 120 ms and pressure > 60
  strikes the OPEN hat at that pressure; eased < 40 or released, a closed hat at velocity 1 chokes it.
- Open hat: light tap rings 210 ms, pressed 80 ms (decay shortened; plus a choke once per hit at >= 120 ms, pressure > 60).
- Chord strum spread vs velocity: 200 ms measured / 198 by design (vel 34); 255 / 258 (vel 14).
- RESTRUM: re-strikes exactly at the two presses, none while eased. RHYTHM: 250 ms steps (8ths at 120 BPM).
- Camera (imagesnap): pad lights confirmed, 8 colours a row on the drum track, two row colours on a chord track; the
  FM-1-drawn screen is visibly lit on the Launchkey (docs/mockups/camera-launchkey-*.jpg).
- Caveats: the simulated pad reports full pressure the instant it is down and velocity 127 or a chosen low value, so
  every threshold (dead zone 24, 60 / 40 hat thresholds, 120 ms / 180 ms holds) is tuned to the simulator, not to
  fingers. Block chord at velocity >= 100 could not be shown from audio (T2's detuned patch reads as 2-3 attacks even
  for three keys struck together); it is covered by the simulation test only. Bell morph not measured.
- Test tip: SIM_ENABLE sends one tick on every encoder (it moved the pressure mode in the PADS view); set modes with
  an injected CC (F0 7D 4C 4B 01 0B 0F 55 41 F7) instead.
- STILL OPEN: USB host link (hub), remembered HOST, audio CPU load figure, feel by hand.

## OVERLAY, MANUAL, EXPAND VIEW (2026-11-29) — FM-1 now runs fork 82be26c
- User: make a second overlay and the manual; wants the Launchkey to EXPAND the FM-1's sonic range (free hard-wired
  engine constants on an empty page), borrowing Neptune's tricks; not just faster access to existing parameters.
- Overlay: `docs/overlay/overlay.html` (Neptune's tool, new labels) + 4 PDFs `overlay-fm1-*.pdf`. Yellow = always,
  orange diamond = synth track (chords, scale degrees), blue ring = drum track / pressing in. NOT yet reviewed by the user.
- Manual: `docs/manual/manual.html` -> `Launchkey-FM1-Manual.pdf` (Chrome headless print).
- Launchkey Play -> FM-1 transport_req (start/stop). Written, not tried on hardware. Record unmapped.
- EXPAND view (LK_VX): drumx_voice.c `dxx[4]` (FM ratio x1..x5, sweep time x1..x17, drive amount, noise Q), eng_fm6.c
  `fmx[NTRK]` (modulators' detune, up to an octave; lk bumps fm6_pgen), ANALOG's off-panel DRIVE (P_E6). 0 = stock;
  JIANT's tests unchanged. Stored in the Launchkey store (magic LKP2, struct grew: earlier stored chords reset).
  Applied every main-loop pass with or without the Launchkey (lk_xapply).
- comp_knob moved to the segment (BTAPP_FN): image now 544 B free. Audio code moved -1014..+26 B.
- Measured (`lk_tunnel.py --expand`, run10; notes sent straight from the Mac): kick DRIVE rms 0.18 -> 0.44; kick SWEEP
  early pitch 55 -> 180 Hz; snare NOISE Q rms x2; tom FM RATIO 290 -> 910 Hz; all back to stock at 0. FM6 MOD DETUNE:
  small on T4's patch (rms +16 %, zero-cross -15 % at 127). Bell and rim show no FM RATIO change (no FM wave).
- Test tip: simulated KEYS never release until SIM is switched off; send notes from the Mac for audio measurements.
- Two research reports (this session's agents) give the menu for more: 22 fixed constants in JIANT's engines; 25
  Neptune techniques. Next candidates the user may pick: ANALOG resonance ceiling (self-oscillation) + drive range,
  unison stereo spread, FM6 feedback beyond 7, DRUM snap / body tune, pitch-mod depth multiplier, accent,
  Neptune's two-way PW, per-note analog spread, pressure range on any knob, LFO one-shot modes, Shift/Func fine/coarse.

## AUTO TUNNEL + FM-1 AUDIO THROUGH THE MAC (2026-11-29, user at the device)
- User: FM-1 audio should come out of the Mac's current output device only in tunnel mode; tunnel mode should start
  by itself when both devices are plugged in. Also reported: could not change track, pads silent on T1 (the tunnel
  was simply not running: only the DIN cable was carrying keys on channel 1).
- `tools/tunnel/lk_tunneld.py`: polls `ioreg` every 1.5 s; both present -> runs the relay (lk_tunnel.py, now re-sends
  "start" every 2 s) + `sox -q --buffer 256 -t coreaudio FM-1 -d`; restarts sox when macOS's default output device id
  changes (ctypes CoreAudio). Stands aside while the Neptune app runs or a PAUSE file exists.
- `tools/tunnel/tunnel.sh install|uninstall|pause|resume|status|log`: LaunchAgent com.launchkeyfm1.tunnel, installed
  copy in ~/Library/Application Support/LaunchkeyFM1 (own venv; outside Documents for TCC), log
  ~/Library/Logs/launchkeyfm1-tunnel.log. INSTALLED AND RUNNING. PAUSE IT before installs/tests (`tunnel.sh pause`).
- Verified with the Mac mic when started from this session: room 0.0013 -> 0.0305 with FM-1 drums. NOT verified
  under launchd (my mic check hung; a microphone-permission prompt for Python may be on screen; no screen access).
- `tools/tunnel/fm1audio.swift` (AVAudioEngine pass-through, lower latency) does NOT work yet: taking the FM-1 as input
  moves the engine's output to the FM-1 too (-10875 / -10851). sox is the working path; its latency is unmeasured.
- Track selection on the FM-1: the ALGORITHM encoder. Offered: Launchkey Up / Down as track -/+ (not built).

## EVERY LAUNCHKEY BUTTON ASSIGNED (2026-11-29) — FM-1 runs fork 422536c
User approved all suggested assignments. lk_host.c lk_button / lk_padact / lk_edit_mod:
Up/Down = track +/- (wrap; Shift: preset +/-), Play (Shift: restart), Record = song_rec_toggle, bank (Shift: first /
last view), > = PADS view toggle, Settings = EXPAND view toggle, Arp = P_AMODE on/off, Scale = next scale (Shift: next
root), Shift + knob = fine (1 per 4 clicks), Func + knob = coarse (quarters + default; exact for plain track params),
Shift + pad = mute drum lane / clear stored chord, Func + pad = cycle that drum sound's pressure way (dx_pkv, store
LKP3 with pk[8] at the end; an LKP2 store still loads). Header shows a word for 1.2 s (lk_say).
Verified on hardware via tunnel: Up/Down incl. wrap, > toggle, Settings, Scale. The rest: simulation only
(tests/lk_host_test.c, 37+ checks). JIANT's tests unchanged. Overlay and manual updated and reprinted.
Tunnel service must be paused for installs/tests: `tools/tunnel/tunnel.sh pause` ... `resume`.

## FM-1 AUDIO THROUGH THE MAC FIXED (2026-11-29) — FM-1 runs fork f7e7333
- User heard nothing from the Mac and pointed out my earlier mic check may have heard the FM-1's own speaker. Right:
  JIANT's USB audio follows MASTER unless MENU > AUDIO > USB LEVEL is FIXED; with MASTER down the USB stream was
  digitally silent (RMS 0.000). Not a permission problem.
- Fix: `lk_usb_fix` (set by the tunnel's start, cleared by its stop) ORed into `fx_usb_fixed` in ui_input.c: while the
  tunnel is on, USB audio is at full level whatever MASTER is; MASTER then only sets the FM-1's speaker / phones.
- Verified with the FM-1's MASTER down (its speaker silent, per the user): USB RMS 0.136; Mac microphone 0.0015 room
  -> 0.043 with notes, with the audio coming from the launchd service's sox. So the service path works.
- Lesson: an acoustic check must rule out the device's own speaker; prefer the digital capture, and say what a
  microphone could be hearing.
- My fm1audio experiments had left the FM-1's rate at 48 kHz; set back to 44.1 kHz (both work).

## WAKE ON LAUNCHKEY INPUT, IDLE SHOW, CONTINUOUS PAD RAINBOW (2026-11-29)
- FM-1 fork bc38fac INSTALLED: any Launchkey key / pad / knob / button resets JIANT's SCREEN OFF + SAVER timers and
  wakes a dark or saver screen at once (lk_awake: scrn.idle, scr_wake; the touch is played, not swallowed). While the
  FM-1's screen is off or on its saver, the pads run an idle show: green squares one after another (top row, bottom
  row), held, dark, repeat; pad lights restored on wake. Simulated only (no way to make the FM-1 sleep on demand).
  NOTE: this is the driver's show; the Launchkey's own "Vegas Mode" setting was not touched (its control number is
  not known; if the stock show appears over ours, find and switch it off).
- Pad pressure colours were Neptune firmware's pad_value (7 fixed colours). HY3 BUILT, NOT FLASHED:
  `patches/rainbow.S` replaces pad_value in its own slot (file 0x1A80C-0x1A861, exactly 86 B): hue red -> yellow ->
  green -> blue -> magenta in 1024 steps of the 16-bit pressure = 127 distinct colours over aftertouch 1..127.
  HY3 differs from HY2 in the tag + 68 bytes inside that slot only; the only pointer into the slot is the listener
  registration at 0xE0AC (-> pad_value). `tools/flash_hybrid.sh` now defaults to HY3 and pauses / resumes the tunnel
  service around the flash. Needs the user's go-ahead (Launchkey flash). After it: set BUILD_TAG in fm1_config.py to
  HY3, run verify_patches / test_hybrid, and photograph a pressure sweep with the camera.
  The Neptune app also gets the smoother rainbow (same Launchkey firmware).

## CRACKLING: CAUSE WAS THE MAC PASS-THROUGH, NOT THE FM-1 (2026-11-29)
- User reported substantial crackling and asked whether moving JIANT's audio code caused it. Measured instead of argued:
  - FM-1's own USB stream (digital capture, `tools/closedloop/glitch.py`): no dropouts, no clipping (peak 0.66 with
    drums + two loud chords), clean under heavy tunnel traffic (200 msg/s encoders / CCs), clean over 2 minutes.
  - `sox -V3 --buffer 256 -t coreaudio FM-1 -d` (what the service ran): "unhandled buffer overrun. Data discarded."
    29 times in 20 s. With --buffer 8192: none in 20 s. Microphone at the Mac's speakers: 55 gaps in 45 s.
  So: my small-buffer sox pipe between two unsynchronised clocks was the crackle.
- Fix: `tools/tunnel/fm1audio.swift` rewritten. It builds a PRIVATE AGGREGATE DEVICE (default output = clock master,
  FM-1 drift-compensated by macOS, FM-1 set to the output's rate: it has 44.1 and 48 kHz) and copies input to output
  inside the aggregate's own IOProc (256-frame cycles). No engine, no second buffer. Rebuilds when the default output
  changes; exits when the FM-1 goes. AVAudioEngine was abandoned: setting a device on one node moves the other, and
  on the aggregate it restarted in a loop.
- `lk_tunneld.py` now runs fm1audio (falls back to sox --buffer 8192 if the binary is missing); `tunnel.sh install`
  builds and copies it. Service reinstalled and running.
- After the fix: microphone 0 gaps in 45 s and 0 in 120 s (59,419 windows); FM-1 stream 0 clicks in 120 s.
- Unexplained, not reproduced: one earlier 45 s capture at 44.1 kHz (three audio clients open at once) had 2 real
  skips in the FM-1's stream (waveform jumps). Later 44.1 kHz and 48 kHz runs had none.
- Test trap: pausing the service stops the tunnel, which lets USB level follow MASTER again (silent if MASTER is down).
- Guardrail-worthy: a fix that trades latency for buffer size must be measured for overruns before shipping.

## HY3 FLASHED (2026-11-29, last act before wrap)
User: "Go ahead and flash it". `./tools/flash_hybrid.sh` (now defaults to HY3, pauses / resumes the tunnel service):
6038 acks, `73 7F 7F 7F`, tag HY3. `fm1_config.py` BUILD_TAG = HY3. verify_patches --trigger pass, test_hybrid ALL
PASSED, pads send polytouch up to 127 in DAW mode. Camera sweep failed to show the pads (Launchkey moved off its
stand: the picture is the ceiling). Hands-on list written to `docs/hands-on-test.md`.

## FORK VERSION STRING (2026-11-29, new session) — BUILT, NOT INSTALLED
Fork commit 6fe1018: FELUCCA_VERSION "V10.8.73-LK" (felucca.c). Plain build passed (no re-record; image 500 B free).
Strings in the image: "JIANT V10.8.73-LK" (editor INFO reply; the web editor only tests the JIANT prefix) and
"V10.8.73-LK  CORE" (crash screen; its 7-character field still shows V10.8.7). Host tests = earlier run (975 ok lines,
same 4 FAIL lines, same stop at motion_test, which now also reports lk_usb_fix undeclared: it never compiled anyway).
Run them with `-e AC79_SDK=$E/fw-AC79_AIoT_SDK -e JIELI_TOOLCHAIN=$E/jieli/toolchain` or they stop early at fm1pkg_make.
Package: external/flash/felucca-lk-6fe1018.fwsc. The FM-1 STILL RUNS bc38fac. To install (after the user's go-ahead):
tunnel.sh pause; fm1_install.py PACKAGE --yes; tools/closedloop/fm1_info.py must print JIANT V10.8.73-LK; tunnel.sh
resume. ABOUT page and splash with the longer string: not seen on the device.

## HY4 BUILT, NOT FLASHED (2026-11-29, new session): white at the top of the pressure rainbow (user request)
`patches/rainbow.S` rewritten table-driven: 5 segments (red, yellow, green, blue, magenta, WHITE at full pressure),
pressure * 5, one recipe byte a segment; exactly 86 B (no `.align` in it: that padded the section to 88 B, over the
`bx lr` stub at 0x1A862). `firmware/hybrid-fw-HY4.syx`: 71 bytes differ from HY3, all inside the slot or the tag
(checked by script); arithmetic emulated in Python (127 distinct colours, FFFFFF at the top). The Launchkey STILL
RUNS HY3. After the user's go-ahead: `./tools/flash_hybrid.sh` (defaults to HY4), set BUILD_TAG = "HY4" in
fm1_config.py, verify_patches --trigger, test_hybrid, and have the user look at a pressure sweep.

## FM-1 SCREEN WHITE INSTEAD OF BLACK (user question, 2026-11-29): not a night mode
All 7 JIANT palettes (MENU > DISPLAY > COLOR) have a black background. V10.8.63 added MENU > DISPLAY > PANEL
AUTO / A / B (lcd.c): B flips the panel's colour inversion (for late-2026 units, flash id 0xB36014; upstream marks it
an untested hypothesis). A wrong A / B for the unit shows as a negative picture (white background). The fork did not
touch lcd.c. Told the user to try PANEL A / B; answer pending. Upstream has released V10.8.74 (not looked at).

## HY4 FLASHED, FORK 6fe1018 INSTALLED (2026-11-29, user: "let's flash with the new firmwares")
- Launchkey: `./tools/flash_hybrid.sh` -> 6038 acks, `73 7F 7F 7F`, tag HY4. BUILD_TAG = "HY4". verify_patches
  --trigger pass, test_hybrid ALL PASSED. The white top of the rainbow NOT seen (needs the user's eyes).
- FM-1: fm1_install.py felucca-lk-6fe1018.fwsc; fm1_info.py reads "JIANT V10.8.73-LK". Tunnel service resumed and on.
- Open with the user: did MENU (hold HOME) > DISPLAY > PANEL A / B fix the white background? Then the hands-on list.

## DIRECT-LINK TEST STARTED BY THE USER; TWO MENU BUGS FOUND; FORK 7172362 BUILT, NOT INSTALLED (2026-11-29)
- User on the direct link (hub, no Mac). HOST reached with KNOB 1 only: OCT+ / OCT- seemed stuck at AUDIO / STEREO.
  Cause (upstream bug, found by a subagent, verified in ui_menu.c): the OCT path did not set ui.force and draw_menu's
  signature does not cover usb_out / usb_host_want, so the value stepped but was not redrawn. Fixed: ui.force = 1.
- FORK BUG (mine): the HOST-at-power-on flag was written to favorites.factory[15][13], which is VELOCITY / VEL MIN
  (vel_kb.h VEL_SET): every change of the USB row overwrote them (HOST = HARD / 30) and a later VELOCITY change
  dropped the flag. Fixed: flag is bit 7 of [15][15] (PANEL's byte, bits 0-1 used); main.c moves an old 0xA5 over
  and puts VELOCITY back to NORMAL / 20 (the user's earlier values are lost).
- Fork 7172362, package external/flash/felucca-lk-7172362.fwsc, plain build (492 B free), host tests = before.
  NOT installed: the FM-1 is in HOST mode, off the Mac; needs it back on the Mac and the user's go-ahead.
- Direct link result so far: Launchkey powered, HOST set, Launchkey restarted; FM-1's message not yet reported.

## DIRECT LINK: FM-1 HOST IS UP BUT SEES NO DEVICE (2026-11-29, user's report)
- After an FM-1 restart it shows "USB HOST: PLUG A MIDI KEYBOARD" (so HOST is remembered at power-on: WORKS) and
  nothing after: no "NOT USB MIDI", no "READY". By usb_host.c that means no device on the line at all, not even the
  hub. Suspects: FM-1 not in the hub's upstream port / wrong cable or adapter; hub waits for VBUS from its host (the
  FM-1 drives none). Cabling details asked, not yet answered.
- USER REQUEST: the Launchkey's screen must show SOME text stand-alone (it is blank: the display lock draws only
  layer 0 and nobody fills it). Plan (not built, needs the Launchkey on the Mac to measure first): hybrid code copies
  a prebuilt 128x64 status picture ("FM-1 MODE / NO HOST" + bank name) from the free table space (0x400-0x6600) into
  the layer-0 bitmap and sets flag2 + dirty when the encoder class is 0x10; the FM-1's first frame replaces it.
  Open: buffer + flag addresses (poke and read back with oled_dump first), and a hook that runs at boot, not only on
  the first press (none known outside the no-touch regions).
- Planned for the fork too: an on-screen readout of what the host code sees (line state, device class).

## HY6 FLASHED: LAUNCHKEY STATUS SCREEN STAND-ALONE (2026-11-29) — camera-confirmed
- `patches/hybrid.S` fm1_status: with no DAW mode, copies the bank's status picture (patches/status.bin, 3 x 1024 B,
  made by tools/lkstatus/gen_status.py; "LAUNCHKEY FM-1 HY6 / NO FM-1 LINK / plain MIDI controller / KNOBS: <bank>")
  into the layer-0 page buffer, then show(0, 8) (0x105C0) AND the stock follow-up 0x106B4(0, 0, 0x20000034).
  HY5 lacked the second call and drew nothing: show() resets the layer's content list ([0x2000ED54] = 0); 0x106B4
  adds the bitmap element back ([0x2000ED54] = 3) and sets dirty. State byte 2 (0x2000F3B2) = bank + 1 on screen;
  cleared on a press in DAW mode so the picture returns after a host leaves.
- LIMIT: drawn on the first press after power-on, not at power-on (the only hook is the press listener). A main-loop
  hook would run with nobody touching the device: a fault there cannot be reflashed away. Not done; user's call.
- Camera works again (Launchkey in frame): `imagesnap`, crop (420,30,720,220). Leaving DAW mode clears flag2 (blank).
- Display facts measured: compositor 0xA682 draws only when dirty; [8] = display on; screen timeout countdown at
  0x2000F374 (~14 min); debug CALL passes only r0, r1.

## FORK 2aa4a48 BUILT, NOT INSTALLED: HOST READOUT (2026-11-29)
- usb_host.c uh_dg / uh_dg_say: while HOST is on and no keyboard runs, every 4 s the FM-1's message line says in turn
  "HOST L<line> S<stage> H<hub ports>" and "<class> <vid>:<pid> P<port status>" (legend in the comment above uh_dg).
  Short on purpose: the FM-1 cut "USB HOST: PLUG A MIDI KEYBOARD" after PLUG on the user's screen.
  Includes 7172362 (menu OCT redraw, HOST flag off VELOCITY's byte). Package external/flash/felucca-lk-2aa4a48.fwsc.
  Plain build, image 492 B free, segment 48,224 B. Host tests NOT re-run for this commit (segment-only, host-mode code).
- NOT installed: the FM-1 stayed in HOST mode (not on the Mac's USB). User must set USB to STEREO (KNOB 1) or hold
  OCT- at power-on. The user's "have at it" (2026-11-29) covers this install.
- Hub: UGREEN 5-in-1 USB-C (HDMI, PD 100 W pass-through), a captive USB-C plug made for a laptop's USB-C port.
  Whether it shows itself to a host that gives no VBUS / has no USB-C source role is unknown; the readout's L value
  will say (L0 = nothing pulls the line up).

## HOST LOCK-OUT (user, 2026-11-29: "what if it got bricked this way?") — fork c333b61 BUILT, NOT INSTALLED
- Fact: with fork 6fe1018 a remembered HOST leaves NO remote way back. A host is no USB device; TRS MIDI IN drops
  SysEx (midi_uart.c um_byte); Bluetooth is removed. Hand escapes, all verified in the source: MENU > SYSTEM > USB
  off HOST (KNOB 1; OCT keys work but the screen does not follow, fixed in 7172362); OCT- held at power-on
  (main.c: fm1_in.buttons bit 0 = FM1_BTN_OCT_DOWN); OCT- + OCT+ held 5 s while running = chip update mode
  (main.c:446; NOT at power-on: there the pair opens panel_setup). A crash or failed boot also starts as a device.
- Fix in the fork (usb_host.c uh_role, called from main.c while the menu's USB is HOST): nothing on the line for 6 s
  -> device for 5 s; a host that sends a SETUP keeps it a device while configured and not suspended; else host
  again. A keyboard or hub on the line keeps it a host. Its own switches are not announced. Cost: a ~50 ms main-loop
  pause at each switch while HOST is set and nothing is attached.
- UNTESTED on hardware. First test after install: set HOST with the Mac attached; the FM-1 must reappear on the
  Mac within ~10 s by itself. Assumption to check there: a computer on the cable reads as line 0.
- Guardrail added.

## c333b61 INSTALLED; ITS HOST FALL-BACK FAILED ON THE DEVICE; a368924 BUILT, NOT INSTALLED (2026-11-29)
- FM-1 runs c333b61 (menu OCT redraw, HOST flag off VELOCITY, host readout, first uh_role). It answered INFO.
- `tools/closedloop/fm1_host_escape.py` (new; MENU_SET id 11 value 5 = HOST; v14 = value + 8192, low 7 bits first):
  the FM-1 left the Mac at 0.6 s and did NOT come back (70 s watched). THE FM-1 IS IN HOST MODE AGAIN, off the Mac,
  put there by my test. Needs the user's hands once more (KNOB 1 to STEREO, or OCT- at power-on).
  My first, wrongly encoded MENU_SET set the USB row to AUDIO (0) for a moment.
- Cause (read, then reproduced in a test): menu_items.c usb_serial_apply runs every UI frame with the menu closed
  and wrote uh.want = usb_host_want, undoing uh_role's uh.want = 0 at once.
- a368924: uh_role moved to firmware/src/uh_role.h and only sets the phase uh_ro.dev; usb_serial_apply is the one
  writer (uh.want = usb_host_want && !uh_ro.dev); main.c clears the phase when the menu is off HOST.
  `tests/uh_role_test.c` (macOS cc, command in its header) models the frame loop, the switch, a computer / keyboard /
  nothing: 8 checks pass; the same test with the old line fails. Package external/flash/felucca-lk-a368924.fwsc.
- Still an assumption until run on the device: a computer on the cable reads as line 0 to the FM-1's host side.
- NEXT: user frees the FM-1; install a368924; run fm1_host_escape.py --restore (expect: gone, back within ~10 s).

## a368924 INSTALLED: HOST LOCK-OUT FIXED, PROVEN ON THE DEVICE (2026-11-29)
- `fm1_host_escape.py`: MENU_SET HOST -> FM-1 gone at 0.6 s, BACK BY ITSELF at 7.3 s, stayed 45 s+, INFO answers,
  the tunnel service restarted with it. The menu's USB row is STILL HOST (remembered): on the Mac it is a device, on
  a keyboard / hub it is a host. Assumption confirmed on the device: a computer on the cable reads as line 0
  (user read "HOST L0" on c333b61).
- Not yet seen: power-on with HOST remembered and the Mac attached (expect a device ~6 s after start).
- Readout: the user could read only the first half before it left the screen (ui.msg_t = 40 frames). Next build:
  keep it on longer.
- Open: the direct link itself. UGREEN 5-in-1 USB-C hub showed L0 = it does not present itself to the FM-1.

## 9d86d80 INSTALLED (2026-11-29): readout lines stay 5 s each (re-said every second)
FM-1 answers INFO after the install; USB row still HOST; on the Mac throughout the 30 s watched after the installer
returned (so the remembered-HOST start either came back before the installer finished or did not apply after an
install: not distinguished). Tunnel resumed. NEXT: the user's direct-link attempt with the UGREEN hub; read the
"HOST L<n> S<nn> H<n>" line. L0 = the hub does not present itself (needs another hub / powered Y cable).

## DIRECT LINK WITH THE UGREEN USB-C HUB: "HOST L0 S00 H0" (user read it, 2026-11-29)
The hub does not present itself to the FM-1 (nothing pulls the line up). Not a firmware matter on either device:
the FM-1 gives no VBUS and does no USB-C role negotiation, which a laptop-style USB-C dock waits for. Needs other
hardware: a classic self-powered USB 2.0 hub (own adapter, separate upstream port) or a power-injecting Y cable.
Even then a hub may wait for VBUS from its host; JIANT's notes say "a powered hub" works, model unknown.
The fork's host code beyond "line seen" is therefore STILL UNTESTED on a real link (enumeration, TX to the Launchkey).

## Hardware suggested for the direct link (2026-11-29; NOT tested, the user may buy it)
Spec-compliant hubs keep D+ low until they see VBUS from their host (USB 2.0 7.2.1; hub chips' VBUS_DET), and a USB-C
dock also waits for CC. The FM-1 gives neither. Suggested instead: a passive power-injecting OTG Y adapter, AuviPal
UOC2 (micro-USB plug to the host, micro-USB socket for 5 V, USB-A socket for the keyboard; made for Fire Stick / Pi
Zero) + a micro-USB-socket-to-USB-C-plug adapter into the FM-1; the Launchkey on its own USB-A-to-C cable. 5 V then
reaches both the Launchkey and the FM-1's port (which charges from it). Assumed, not confirmed: the adapter is plain
wiring, and the C adapter passes D+ / D-.

## 2026-12-03
- User reports the direct Launchkey-FM-1 link is working (details not given: hardware used, what was seen). Final 2 in ralph_task.md stays open until they say what works.
- User asked about flashing from the phone via an artifact. Answer given: not on iPhone (no Web MIDI in iOS web views); both devices flash over USB-MIDI SysEx (FM-1: request/response, web/fm1ota.js; Launchkey: .syx). Nothing built.

## SESSION WRAP (2026-12-03)
Done this session (details in the sections above):
- Launchkey HY4 -> HY5 -> HY6: pressure rainbow ends in white; stand-alone status screen on the first press
  (camera-confirmed). Power-on status text: not to be built (user).
- FM-1 fork 6fe1018 -> 9d86d80: version string, menu OCT redraw, HOST flag moved off VELOCITY's byte (migration),
  host readout (5 s per line), uh_role automatic host/device alternation (proven: fm1_host_escape.py), simulation
  test tests/uh_role_test.c.
- DIRECT LINK WORKS (user, 2026-12-03): AuviPal 2-in-1 micro-USB OTG + power adapter (UOC2) with a micro-USB-to-USB-C
  adapter into the FM-1, Launchkey on the USB-A socket, 5 V charger on the micro-USB socket. The UGREEN USB-C hub
  does not work (HOST L0 S00 H0). So the fork's host code (enumeration, TX) has now run on a real link. Not
  individually reported: screens, lights, crackle on the FM-1 output, HOST remembered at power-on.
- Flashing from a phone: not possible as an artifact on iPhone (no Web MIDI); user decided the MacBook stays the
  flasher for both devices. Nothing to build.
State: Launchkey HY6; FM-1 fork 9d86d80, USB row HOST; tunnel service installed (resumed at last check).
NEXT: ask what the user saw on the direct link (hands-on-test G 3-4); hands-on test parts A-F, H; then pressure
thresholds, next EXPAND batch, FM-1 CPU load. Unanswered: did PANEL A/B fix the white FM-1 background.

## PUBLISHED ON GITHUB (2026-12-03, user request)
- **https://github.com/chchatham/launchkey-fm1** (public, AGPL-3.0 as Neptune; this folder; remote `github`, branch main).
  Not in it: `firmware/`, `*.syx`, `*.bin`, `external/`, `.venv`, the two .ralph logs (see `.gitignore`).
- **https://github.com/chchatham/JIANT-launchkey** (public, a GitHub fork of juanjiant-bit/JIANT, GPL-3.0-only; branch
  `launchkey-host-out` is its default; remote `fork` in `external/JIANT-v10.8.73`). Fork commit b33b217 adds the fork
  notice (README, LICENSING.md, CONTRIBUTING.md) and copyright lines; comments and documents only. Issues on, wiki off,
  GitHub Actions OFF (upstream's 8 workflows would otherwise run there). No firmware packages released.
- THE FM-1 STILL RUNS 9d86d80; b33b217 differs only in comments and was built (passes) but not installed.
- Before publishing: absolute home paths removed from tools; Neptune checkout found through NEPTUNE_DIR or a sibling
  folder (`NeptuneSoftSynth` or `neptune-groovebox`); camera photos cropped to the device; manual corrected (OTG
  adapter instead of a powered hub, HOST fall-back, install section) and reprinted; README with credits and disclaimers.
- Verified: HY6 rebuilt with the edited scripts = the installed build byte for byte; NPF built from the PUBLIC Neptune
  repo + stock 1563 = the local NPF byte for byte; fork builds, its three lk host tests pass.
- Not done (user's call): telling JIANT's author about the fork (his CONTRIBUTING.md invites it); a release with a
  built .fwsc; first-flash-from-stock instructions for the hybrid (never tried).
