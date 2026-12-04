# JIANT FM — MIDI Implementation Catalog

Firmware version: **V10.8.72** (2026-11-28).
Source: `docs/MIDI.md` and `docs/NRPN.md` from the JIANT repo; `firmware/src/midi_control.c`.
The JIANT FM is custom firmware for the M-VAVE FM-1. Its MIDI implementation is **different
from the stock M-VAVE firmware** (which uses CC 0–23 on a separate Effect Channel).

---

## 1. Connections

| Port | Direction | Notes / SysEx / Clock |
|---|---|---|
| USB device ("FM-1") | In + Out | SysEx yes; Clock source "USB+BT" |
| TRS 3.5 mm | In only | No SysEx; Clock source "TRS" |
| Bluetooth MIDI ("JIANT FM-1") | In + Out | No SysEx; Clock source "USB+BT" |
| USB HOST | In only | Class-compliant keyboard; no power; experimental |

All inputs are always on and merged. Only the clock source is selectable.

## 2. Channel Routing

- **ROUTE** (GLO > SYSTEM, KNOB 3): `CH1-6` (default: channel N → track N; channels 7–16
  ignored except ch 16 for PC and NRPN) or `SEL` (all channels → selected track).
- **MIDI BASE CH** (1–11, default 1): track N uses channel BASE + N − 1.
- **KEY SPLIT**: splits one MIDI channel between two tracks at a split note (default 60).
- 6 tracks total (MENU > AUDIO > TRACKS 6 needed for tracks 5–6).

## 3. Fixed CC Map

Always active when MIDI MAP is FACTORY or CUSTOM ADD.

### 3a. Standard CCs

| CC | Parameter | Range | Notes |
|---|---|---|---|
| 1 | Mod Wheel (MODW) | 0–127 | MOD matrix source |
| 5 | GLIDE | 0–127 | Portamento time |
| 7 | LEVEL | 0–127 | Track volume |
| 10 | PAN | 0–127 | |
| 11 | Expression (EXPR) | 0–127 | MOD matrix source; reads full 127 until first CC11 |
| 16 | Engine E1 (EDIT 1 knob 1) | 0–127 | |
| 17 | Engine E2 (EDIT 1 knob 2) | 0–127 | |
| 18 | Engine E3 (EDIT 1 knob 3) | 0–127 | |
| 19 | Engine E4 (EDIT 1 knob 4) | 0–127 | |
| 20 | Engine E5 (EDIT 2 knob 1) | 0–127 | |
| 21 | Engine E6 (EDIT 2 knob 2) | 0–127 | |
| 22 | Engine E7 (EDIT 2 knob 3) | 0–127 | |
| 23 | Engine E8 (EDIT 2 knob 4) | 0–127 | |
| 64 | Sustain pedal | ≥64 on | |
| 71 | Engine resonance | 0–127 | Engine-dependent target (§3b) |
| 72 | REL (release) | 0–127 | |
| 73 | ATK (attack) | 0–127 | |
| 74 | Engine brightness/cutoff | 0–127 | Engine-dependent target (§3b) |
| 75 | DEC (decay) | 0–127 | |
| 91 | REV send | 0–127 | |
| 93 | CHORUS send | 0–127 | |
| 94 | DLY send | 0–127 | |
| 102 | Post-filter cutoff (FCUT) | 0–127 | |
| 103 | Post-filter resonance (FRES) | 0–127 | |
| 104 | DIST drive | 0–127 | |
| 105 | SUS level | 0–127 | Not the pedal |

### 3b. Engine-Dependent CC 74 / CC 71

| Engine | CC 74 (brightness) → | CC 71 (resonance) → |
|---|---|---|
| ANALOG | CUT (E5) | RES (E6) |
| PHASE | DCW (E3) | — |
| MATH | FILTER CUT | FILTER RES |
| VOICE | — | Q (E7) |
| STRING | BRIGHT (E3) | DECAY (E2) |
| DRUM-X | TONE (E3) | — |
| WEST | FOLD (E1) | RES (E7) |
| FM6 | MLVL (E3) | — |
| ADD | BRIGHT (E2) | FORMNT (E6) |
| ANIMAL | PRESS (E2) | E3 |
| WHEEL | — | — |
| EXT | — | — |

### 3c. Channel Messages (non-CC)

| Message | Behaviour |
|---|---|
| Note On/Off | Plays routed track; vel 0 = note-off |
| Pitch Bend | ±2 semitones default; RPN 0 sets range 0–24 semi + 0–99 cents |
| Channel Aftertouch | MOD matrix source (AT) |
| Poly Aftertouch | Ignored |
| CC 120 | All Sound Off |
| CC 121 | Reset All Controllers (keeps bend range) |
| CC 123 | All Notes Off (honours pedal) |

## 4. Program Change

| Channel | PC value | Action |
|---|---|---|
| Track channel | 0–N | Load preset N+1 into that track |
| Channel 16 | 0–3 | Jump to song section A–D |
| Channel 16 | 16–21 | Load project 1–6 (stopped only) |

Bank Select (CC 0 / CC 32) is ignored.

## 5. NRPN (14-bit)

Encoding: CC 99 (MSB), CC 98 (LSB) set the parameter; CC 6 (MSB) + CC 38 (LSB) set
the value. 14-bit: v = min + (x × (max−min) + 8191) / 16383. CC 6 alone is 7-bit.

### 5a. Track Parameters (CC 99 = 0)

| CC 98 | Name | Range | Notes |
|---|---|---|---|
| 0 | LEVEL | 0–127 | |
| 1 | ATK | 0–127 | |
| 2 | DEC | 0–127 | |
| 3 | SUS | 0–127 | |
| 4 | REL | 0–127 | |
| 5 | FILTER | −64–63 | |
| 6 | PITCH | −64–63 | |
| 7 | SHAPE | −64–63 | |
| 8 | LOOP | 0–1 | |
| 9 | RATE | −14–127 | |
| 10 | WAVE | 0–5 | LFO wave |
| 11 | PHASE | −1–127 | |
| 12 | FADE | 0–127 | |
| 13 | PITCH | −64–63 | LFO pitch |
| 14 | FILTER | −64–63 | LFO filter |
| 15 | SHAPE | −64–63 | LFO shape |
| 16 | AMP | 0–127 | LFO amp |
| 33 | DIST | 0–127 | |
| 34 | CHORUS | 0–127 | |
| 35 | DLY | 0–127 | |
| 36 | REV | 0–127 | |
| 38 | GLIDE | 0–127 | |
| 39 | PAN | −64–63 | |
| 44 | DETUNE | 0–127 | |
| 61 | (varies) | varies | ATK / RTRG / LANG / KEY MAP by engine |
| 62 | CHANCE | 0–127 | |
| 63 | HUMAN | 0–127 | |
| 64 | ATK | 0–127 | |
| 65 | TIME | 0–127 | |
| 66 | DEC | 0–127 | |
| 67 | SUS | 0–127 | |
| 68 | GATE | 0–127 | |
| 69 | REL | 0–127 | |
| 70 | REC Q | 0–127 | |
| 71 | MORPH | 0–127 | |
| 72 | C.LEN | 0–64 | |
| 73 | DRIFT | 0–127 | |
| 74 | (varies) | varies | IMAGE / LYRIC by engine |
| 75 | DUST | 0–127 | |
| 76 | CHORD | 0–11 | |
| 77 | VOICING | 0–3 | |
| 78 | DEPTH | 0–127 | |
| 79 | STRUM | 0–127 | |
| 80 | VEL | 0–127 | |
| 81 | ROTATE | −32–32 | |
| 82 | PITCH | −24–24 | |
| 83 | (varies) | 0–127 | IMAGE / KICK by engine |
| 84 | (varies) | 0–127 | SNARE / CONS by engine |
| 85 | CLAP | 0–127 | |
| 86 | HATCL | 0–127 | |
| 87 | HATOP | 0–127 | |
| 88 | TOM | 0–127 | |
| 89 | RIM | 0–127 | |
| 90 | BELL | 0–127 | |
| 92 | TONE | −64–63 | |
| 95 | SLEW | 0–127 | |
| 96–111 | LEVEL (×16) | 0–127 | Per-row levels |
| 113 | CUT | 0–127 | Filter cutoff |
| 114 | RES | 0–127 | Filter resonance |

### 5b. Engine Parameters (CC 99 = 0, CC 98 = 115–122)

| Engine | 115 | 116 | 117 | 118 | 119 | 120 | 121 | 122 |
|---|---|---|---|---|---|---|---|---|
| ANALOG | WAVE 0–8 | DETUNE 0–127 | MIX 0–127 | NOISE 0–127 | CUT 0–127 | RES 0–127 | DRIVE 0–127 | INT −24–24 |
| PHASE | WAVE 0–7 | WAVE2 0–8 | DCW 0–127 | ENV 0–127 | DETUNE 0–127 | LINE 0–1 | SUB 0–127 | FB 0–127 |
| FM6 | ALG 0–32 | FB −7–7 | MOD −64–63 | RATIO −16–16 | MEG −64–63 | VMOD −7–7 | DETUNE 0–127 | SLOT 0–40 |
| MATH | CHIP 0–3 | WAVE 5–6 | ALGO 0–191 | VAR 0–127 | MOTION 0–255 | GRIT 0–127 | BEND 0–127 | LOOP 0–127 |
| VOICE | VOWEL 0–127 | VOWEL2 0–127 | TALK 0–127 | SHIFT −12–12 | BUZZ 0–127 | BREATH 0–127 | Q 0–127 | RAND 0–127 |
| WHEEL | REG 0–15 | SUB −8–8 | BODY −8–8 | TOP −8–8 | PERC 0–6 | CLICK 0–127 | DRIVE 0–127 | ROTOR 0–2 |
| STRING | EXCITE 0–5 | DECAY 0–127 | BRIGHT 0–127 | POS 0–127 | STRETCH 0–127 | BODY 0–127 | SIZE 0–127 | BOW 0–127 |
| DRUM-X | MORPH 0–127 | TUNE 0–127 | TONE 0–127 | DECAY 0–127 | NOISE 0–127 | FM ENV 0–127 | FOLD 0–127 | DRIVE 0–127 |
| ADD | MODE 0–9 | MORPH 0–127 | BRIGHT 0–127 | PARTIAL 0–127 | SHIFT −64–63 | COMB 0–127 | DECAY 0–127 | MOTION −64–63 |
| ANIMAL | MODE 0–4 | TOUCH 0–127 | COUPLE 0–127 | CAP 0–127 | HYST −64–63 | RATE 0–127 | GROUP 0–15 | FM 0–40 |
| EXT | SOURCE 0–4 | GAIN 0–127 | GATE 0–127 | PLAY 0–1 | WIDTH 0–127 | RING 0–127 | BITS 0–127 | RATE 0–127 |

### 5c. Global Parameters (CC 99 = 1, channel 16)

| CC 98 | Name | Range | Notes |
|---|---|---|---|
| 0 | BPM | 40–240 | |
| 1 | SWING | 0–100 | |
| 3 | TUNE | −50–50 | Master tune |
| 4 | TIME | 0–66 | Delay time |
| 5 | FEEDBK | 0–120 | Delay feedback |
| 6 | TONE | 0–127 | Delay tone |
| 7 | MIX | 0–127 | Delay mix |
| 8 | SIZE | 0–127 | Reverb size |
| 9 | DAMP | 0–127 | Reverb damping |
| 10 | RATE | 0–127 | Chorus rate |
| 11 | DEPTH | 0–127 | Chorus depth |
| 13 | REL | 0–100 | Reverb release |
| 17 | DJ FILT | −64–63 | |
| 21 | CLIP | 0–100 | |
| 24 | TYPE | 0–4 | |
| 25 | PUNCH | 0–100 | |
| 26 | DUCK | 0–100 | |
| 27 | STEREO | −64–63 | |
| 28 | WIDE | 0–127 | |
| 29 | MOD | 0–127 | |
| 30 | RATE | 0–127 | Slicer rate |
| 31 | PRE | −24–100 | |
| 32 | FILT | −64–63 | |
| 33 | WIDE | 0–127 | |
| 34 | PITCH | −12–12 | |
| 35 | SPRAY | 0–127 | |
| 36 | ALL TR | −14–14 | Transpose all tracks |
| 37 | MODE | 0–2 | |
| 38 | PAT | 1–16 | Pattern select |
| 39 | RATE | 0–5 | Auto-pan rate |
| 40 | DEPTH | 0–127 | Auto-pan depth |
| 41–46 | T1–T6 | 0–1 | Track mute |
| 47 | FX | 0–1 | FX mute |
| 48 | LEN | 1–16 | |
| 49 | QUANT | 0–1 | |
| 50–65 | PITCH (×16) | −24–24 | Per-row pitch |
| 66 | MOD | 0–127 | |
| 67 | TYPE | 0–2 | |
| 68 | PING | 0–1 | |
| 69 | LEN | 1–64 | |
| 70 | RES | 0–2 | |
| 71 | DRIVE | 0–100 | |
| 72 | R TIME | 0–6 | Reverb time preset |

## 6. MIDI LEARN

- **MIDI MAP modes**: FACTORY (fixed map only), CUSTOM ADD (fixed + learned; learned wins), CUSTOM (learned only)
- **10 slots max**. One CC per parameter.
- **Reserved** (never learnable): CC 0, 1, 6, 11, 32, 38, 64, 96–101, 120–127
- Learned CCs are saved with settings, not in a project.

## 7. MOD Matrix Sources

| Source | MIDI message |
|---|---|
| MODW | CC 1 (mod wheel) |
| AT | Channel aftertouch |
| EXPR | CC 11 (expression) |

Set in LFO > MOD (SLOT, SRC, DEST, AMT).

## 8. Clock and Transport

- **Source** (GLO > GLOBAL, KNOB 3): INT (default), USB+BT, TRS
- 24 ppqn, Start / Continue / Stop
- Tempo 40–240 BPM; measured over up to two beats
- If clock stops for 0.5 s while playing, the FM-1 stops
- Song Position Pointer and MTC: **not supported**
- **MIDI OUT CLOCK**: sends clock with CLOCK INT, over USB and BT, never TRS

## 9. MIDI Output

MENU > CONTROL > MIDI OUT:
- **KEYS** (default): own keys only
- **CLOCK**: keys + clock + transport
- **ALL**: also sequencer/arp/punch-in notes, key pressure as channel AT, expression as CC1, pitch bend, panel knobs as NRPN
- **OFF**: nothing

Track N sends on channel N (fixed). No MIDI thru.

## 10. SysEx

- USB only (not TRS or BT)
- Editor protocol, backups, firmware updates
- Accepts DX7 32-voice cartridge (.syx) via web editor (FM6 engine)
- Protocol docs: `web/EDITOR_PROTOCOL.md` in the JIANT repo

## 11. Synth Engines

| Engine | Description |
|---|---|
| DRUM-X | Drum synthesis |
| ANALOG | Virtual analog (SAW3/PLS3 variants) |
| PHASE | Phase distortion |
| FM6 | 6-operator FM (Dexed-based, imports DX7 patches) |
| VOICE | Singing voice (LANG ES/EN/JA, LYRIC) |
| ANIMAL | Nonlinear models (CMOS, PULSE, WHSTL, WING, GLOTT) |
| MATH | Algorithmic/bytebeat |
| WHEEL | Tonewheel organ |
| WEST | West-coast synthesis |
| STRING | Physical modelling string |
| ADD | Additive synthesis |
| EXT | External input (USB audio / SWARM) |

## 12. Effects

DLY, REVERB (5 models), CHORUS, DIST, SLICER, master EQ, PUNCH (punch-in), AUTO PAN.
Filter on every engine: LP, HP, BP, COMB, MS20, LP24.

## 13. Limitations

- No MIDI OUT on TRS
- No MIDI thru
- No MPE
- No polyphonic aftertouch
- No Song Position Pointer or MTC
- No bank select (CC 0/32)
- 10 learned CCs max
- External tempo 40–240 BPM
- SysEx USB only

---

## Stock M-VAVE Firmware MIDI (for reference)

The stock firmware uses a **different** scheme: CC 0–23 on a dedicated "Effect Channel"
(default ch 2), not the note channel. The JIANT firmware replaced this entirely.
Do not mix the two maps.
