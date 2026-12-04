"""Shared configuration for FM1 Launchkey tools."""
import os
import re
import subprocess
import time

import mido

BANK_CCS = {
    0: [16, 17, 18, 19, 20, 21, 22, 23],       # ENGINE: E1-E8
    1: [73, 75, 105, 72, 102, 103, 71, 74],     # ENV/FILTER: ATK DEC SUS REL FCUT FRES BRT RES
    2: [91, 93, 94, 104, 7, 10, 5, 1],          # FX/MIX: REV CHO DLY DIST LVL PAN GLD MOD
}

BANK_NAMES = {0: "ENGINE", 1: "ENV/FILTER", 2: "FX/MIX"}

# Encoder mapping words: 0x20008170 + 4 * control id, encoders are ids 0x38-0x3F.
# Stand-alone they read 0x201000cc (class 0x10, absolute CC cc, channel 1, MIDI port) - measured.
ENCODER_BASE_ADDR = 0x20008170 + 4 * 0x38
PEEK32_ADDR = 0x08008000 + 0xA190 | 1   # ldr r0,[r0]; bx lr  (file 0xA190; as Neptune nepdbg.py)
FM1_STATE_ADDR = 0x2000F3B0        # byte 0 = init done, byte 1 = bank (patches/hybrid.S)
FEATURE_NV_VALUES = 0x2000DD8C     # non-volatile feature values, one byte per feature number
FEATURE_DEFAULTS = {0x64: 0, 0x6C: 2, 0x6E: 0}   # keys channel 1, poly aftertouch, no MIDI clock
BUILD_TAG = "HY6"                  # hybrid build (Neptune NPF + FM-1), tools/build_hybrid_fw.py

_ELF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "patches", "hybrid.elf")


def fm1_symbol(name):
    """Thumb call address of a patch function, read from the linked ELF (never hardcoded)."""
    out = subprocess.run(["arm-none-eabi-nm", _ELF], capture_output=True, text=True,
                         check=True).stdout
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[2] == name:
            return int(parts[0], 16) | 1
    raise KeyError(f"{name} not in {_ELF}")


def running_build_tag():
    """3-character build tag of the connected Launchkey (USB interface string), or None."""
    out = subprocess.run(["ioreg", "-l", "-w0"], capture_output=True, text=True).stdout
    m = re.search(r'"kUSBString" = "Launchkey Mini MK4 25 (\w{3})"', out)
    return m.group(1) if m else None


def find_midi_port(device, direction="output", kind=None):
    """Find a MIDI port by device name and optional kind (DAW/MIDI).

    Returns the port name string, or None if not found.
    """
    names = mido.get_output_names() if direction == "output" else mido.get_input_names()
    for n in names:
        if device in n and (kind is None or kind in n):
            return n
    return None


def format_midi_msg(msg, label, extra=""):
    """Format a MIDI message for console display. Returns the string or None for suppressed types."""
    ts = time.strftime("%H:%M:%S")
    suffix = f"  {extra}" if extra else ""
    if msg.type == "control_change":
        return f"[{ts}] [{label}] CC {msg.control:3d} = {msg.value:3d}  ch{msg.channel + 1}{suffix}"
    elif msg.type == "note_on":
        return f"[{ts}] [{label}] Note ON  {msg.note:3d} vel={msg.velocity:3d}  ch{msg.channel + 1}{suffix}"
    elif msg.type == "note_off":
        return f"[{ts}] [{label}] Note OFF {msg.note:3d}  ch{msg.channel + 1}{suffix}"
    elif msg.type == "pitchwheel":
        return f"[{ts}] [{label}] Pitch {msg.pitch:+6d}  ch{msg.channel + 1}{suffix}"
    elif msg.type == "aftertouch":
        return f"[{ts}] [{label}] ChAT {msg.value:3d}  ch{msg.channel + 1}{suffix}"
    elif msg.type == "polytouch":
        return f"[{ts}] [{label}] PolyAT note={msg.note} val={msg.value}  ch{msg.channel + 1}{suffix}"
    elif msg.type == "program_change":
        return f"[{ts}] [{label}] PC {msg.program}  ch{msg.channel + 1}{suffix}"
    elif msg.type == "sysex":
        hexdata = " ".join(f"{b:02X}" for b in msg.data[:20])
        return f"[{ts}] [{label}] SysEx: F0 {hexdata}{'...' if len(msg.data) > 20 else ''} F7{suffix}"
    elif msg.type == "clock":
        return None
    else:
        return f"[{ts}] [{label}] {msg}{suffix}"
