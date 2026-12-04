# LaunchkeyFM1

## Session Recovery (READ THIS FIRST)
1. Read `.ralph/ralph_task.md` — the anchor. Has all checkboxes. Defines "done."
2. Read `.ralph/progress.md` — what exists, what's broken, what to do next.
3. Read `.ralph/guardrails.md` — learned constraints. Follow every sign.
4. Do NOT re-read the full codebase unless progress.md says something is broken. Trust the files.
5. Pick up the "Current Focus" from ralph_task.md and work on it.
6. Before exiting or if context feels heavy: update progress.md with what you did and what's next.

## Compaction Instructions
When compacting this conversation, preserve:
- Current task and its completion state
- Any new guardrails discovered this session
- Any new known issues
- The exact next step to take
Do NOT preserve: file contents already read, full API/command outputs, failed approaches
(log failures to .ralph/errors.log instead).

## Project Purpose
Use a Novation Launchkey Mini 25 MK4 as a dedicated MIDI controller for the M-Vave JIANT FM
synthesizer. The pads store key combinations for playability as chords, strums, and rhythmic
alternations between single notes and chords, selected according to particular policies.

This is a co-design project: the interface should be designed with the user, not prescribed.

## Architecture (decided; see `.ralph/ralph_task.md`)
- The FM-1 runs a fork of JIANT (https://github.com/chchatham/JIANT-launchkey, local checkout in `external/`,
  git-ignored) that hosts the Launchkey over USB, draws its screen and handles knobs and pads.
- The Launchkey runs a hybrid build of its own firmware (`patches/`, `tools/build_hybrid_fw.py`) on top of the
  Neptune Groovebox build, serving both hosts.
- The Mac is for development only (flashing, the tunnel for testing).

## Reference Material
- `docs/launchkey-mk4-firmware-map.md` — Launchkey MK4 firmware memory map
- `docs/launchkey-mk4-firmware-rules.md` — firmware modification rules and constraints
- `docs/launchkey-mk4-firmware-update-format.md` — firmware update SysEx format
- `docs/launchkey-mk4-control-map.md` — Launchkey MIDI control map
- `docs/jiant-fm-reference.md` — FM-1 / JIANT FM overview and links
- `docs/jiant-fm-midi-catalog.md` — full JIANT FM MIDI implementation (CCs, NRPN, program change)
- JIANT FM open-source firmware: https://github.com/juanjiant-bit/JIANT

## Environment
- **Controller:** Novation Launchkey Mini 25 MK4
- **Synth:** M-Vave JIANT FM
- **Host (if needed):** macOS (Apple Silicon + Intel)
- **Sibling project:** the Neptune Groovebox, same Launchkey hardware (https://github.com/chchatham/neptune-groovebox;
  the author's local checkout is `../NeptuneSoftSynth/`)

## Design Principles
1. **Co-design with the user.** Don't prescribe the interface; explore options together.
2. **Playability first.** Chord/strum/rhythm pads are the core feature.
3. **Eyes-free where possible.** Carry forward the Launchkey-centric philosophy from Neptune.
4. **Firmware is fair game.** The Launchkey MK4 firmware may be modified (same as Neptune).
5. **Licensing awareness.** Check the licence of anything before linking it.
6. **Never publish Novation's proprietary material** (firmware images, Programmer's Reference PDF).
