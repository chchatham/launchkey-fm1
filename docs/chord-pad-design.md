# Chord pads — agreed design (2026-11-29)

Decided with the user. Not built yet. Extends JIANT's own per-track CHORD / STRUM, SCALE and HARMONY features; it does
not replace them.

## Decisions
| Topic | Decision |
|---|---|
| What a pad holds | Both: pads start as the track's scale chords; any pad can be overwritten with captured keys |
| Pads vs drums | All 16 pads follow the track selected on the FM-1: DRUM track = drums, any other = chords |
| Default fill | Bottom row: triads I..vii of the track's SCALE / ROOT, pad 8 = I an octave up. Top row: the same degrees as sevenths, each above its triad |
| Play style | By the hit: hard = tight block chord, soft = spread (up to ~0.3 s). Bottom row strums low to high, top row high to low |
| Pressure after the hit | Configurable per track: TONE (track aftertouch only; the DEFAULT), RE-STRUM, BASS/CHORD rhythm (tempo-locked) |
| Capture | Hold keys, then press and hold a pad for 1 second (no modifier) |
| Storage | With the FM-1's settings: one set per track, kept over power-off, shared by all projects |
| Screen | A pad view: each pad's chord name in the pad's position; the pressed pad highlighted; a cell for the pressure mode |

## Capture guards (user, 2026-11-29)
- Capture only fires when two or more keys were already down before the pad was pressed, and are still down after 1 s.
- The screen's pad view says HOLD: STORING while it counts, then STORED.
- A pad held with no keys down only plays (the user rejected "long press restores the scale chord").
- Restoring: in the PADS view, encoder 8 turned eight clicks right puts the track's scale chords back on all pads.

## Built (JIANT fork, not yet on hardware)
`lk_host.c` / `lk_draw.h`; simulated in `tests/lk_host_test.c`. Chord symbols on the screen are capitals only:
`-` minor, `7`, `M7` major seventh, `-7` minor seventh, `O` diminished, `H7` half-diminished, `+`, `S2`, `S4`, `*` other.
RHYTHM is 8th notes at the song's tempo counted from the press (not locked to the sequencer's grid).
Storage is OBJ_LKPADS at flash 0xD6000 / 0xD7000 (the end of the unused drum-sample reserve; 0xDA000 was taken).

## Build notes
- Storage: JIANT's object store (storage.c, A/B sector pairs). 0xDA000..0xDBFFF is free: a new object there keeps the
  captured pads without touching the settings or project formats.
- Notes go in as ordinary MIDI notes on the selected track's channel (as the drum pads do), so recording, voice
  allocation and MIDI out behave as for a keyboard.
- Everything new goes in the second code area (the main one has 44 B free).
