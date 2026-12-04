#!/usr/bin/env python3
"""Closed-loop test of the hybrid firmware's FM-1 side, with no hands on the Launchkey.

Uses the firmware's own input simulation through the debug command (as Neptune's nepinput.py):
presses Up / Down and turns encoders, and checks what the Launchkey sends on its MIDI port.
Run with the Neptune app CLOSED (stand-alone mode). With --forward the CCs also go to the FM-1,
so a held note can be heard changing (microphone check).

    python -u tools/test_hybrid.py [--forward]

Checks, per bank (ENGINE, ENV/FILTER, FX/MIX, and back round with Down):
  - encoders 1 and 8 send the bank's CC numbers, on channel 1, on the MIDI port
  - nothing arrives on the DAW port
"""
import os
import sys
import time

import mido

from fm1_config import (BANK_CCS, BANK_NAMES, BUILD_TAG, ENCODER_BASE_ADDR, FM1_STATE_ADDR,
                        PEEK32_ADDR, find_midi_port, running_build_tag)

SIM_ENABLE = 0x08008000 + 0x13660 | 1     # (on)
SIM_SET = 0x08008000 + 0x1362E | 1        # (control id, raw 12-bit reading)
UP, DOWN, ENC1, ENC8 = 0x22, 0x23, 0x38, 0x3F
TURN = (0, 1, 3, 2, 0, 1, 3, 2, 0)        # quadrature phases, one direction


def _enc(v):
    return [(v >> s) & 0x7F for s in (28, 21, 14, 7, 0)]


class Dev:
    def __init__(self, forward):
        self.log = []
        self.out = mido.open_output(find_midi_port("Launchkey", "output", kind="MIDI"))
        self.fm1 = mido.open_output(find_midi_port("FM-1", "output")) if forward else None
        self.reply = None
        self.ins = [mido.open_input(n, callback=self._cb("DAW" if "DAW" in n else "MIDI"))
                    for n in mido.get_input_names() if "Launchkey" in n]

    def _cb(self, tag):
        def f(m):
            if m.type in ("clock", "active_sensing"):
                return
            if m.type == "sysex" and len(m.data) == 10 and list(m.data[:5]) == [0, 0x20, 0x29, 0, 0x7D]:
                v = 0
                for x in m.data[5:10]:
                    v = (v << 7) | x
                self.reply = v & 0xFFFFFFFF
                return
            self.log.append((tag, m))
            if self.fm1 and tag == "MIDI" and m.type == "control_change":
                self.fm1.send(m)
        return f

    def call(self, addr, a0=0, a1=0):
        self.reply = None
        self.out.send(mido.Message("sysex", data=[0, 0x20, 0x29, 0, 0x7D] + _enc(addr) + _enc(a0) + _enc(a1)))
        end = time.time() + 2
        while self.reply is None:
            if time.time() > end:
                raise TimeoutError(f"no reply to call {addr:#x}")
            time.sleep(0.002)
        return self.reply

    def peek(self, addr):
        return self.call(PEEK32_ADDR, addr)

    def tap(self, cid):
        self.call(SIM_SET, cid, 0xFFF)
        time.sleep(0.15)
        self.call(SIM_SET, cid, 0)
        time.sleep(0.15)

    def turn(self, cid):
        for ph in TURN:
            self.call(SIM_SET, cid, ph)
            time.sleep(0.03)


def main():
    forward = "--forward" in sys.argv
    tag = running_build_tag()
    if tag != BUILD_TAG:
        print(f"ERROR: running build tag is {tag!r}, expected {BUILD_TAG!r}")
        return 1
    d = Dev(forward)
    fails = 0
    try:
        word = d.peek(ENCODER_BASE_ADDR)
        if (word >> 16) & 0xFF != 0x10:
            print(f"ERROR: encoder word {word:#010x}: DAW mode. Close the Neptune app first.")
            return 1
        d.call(SIM_ENABLE, 1)
        time.sleep(0.3)
        d.tap(0x11)                           # Func: any press runs the first-press init + remap
        steps = [(None, 0), (UP, 1), (UP, 2), (UP, 0), (DOWN, 2), (DOWN, 1), (DOWN, 0)]
        for button, bank in steps:
            if button is not None:
                d.tap(button)
            state = d.peek(FM1_STATE_ADDR)
            del d.log[:]
            d.turn(ENC1)
            d.turn(ENC8)
            time.sleep(0.2)
            ccs = [(t, m.channel, m.control) for t, m in d.log if m.type == "control_change"]
            got = sorted(set(c for t, ch, c in ccs if t == "MIDI" and ch == 0))
            want = sorted({BANK_CCS[bank][0], BANK_CCS[bank][7]})
            stray = [x for x in ccs if x[0] != "MIDI" or x[1] != 0]
            ok = got == want and not stray and (state >> 8) & 0xFF == bank and state & 0xFF == 1
            fails += not ok
            how = "start" if button is None else ("Up" if button == UP else "Down")
            print(f"{'OK  ' if ok else 'FAIL'} {how:5} -> bank {bank} ({BANK_NAMES[bank]}): "
                  f"sent CC {got}, expected {want}; state {state:#010x}; other messages {stray}")
    except Exception as e:                    # report, then always leave simulation mode
        print("ERROR", repr(e))
        fails += 1
    finally:
        try:
            d.call(SIM_ENABLE, 0)
        except Exception as e:
            print("ERROR leaving simulation mode:", repr(e))
            fails += 1
    print("ALL PASSED" if not fails else f"{fails} FAILED")
    return 1 if fails else 0


if __name__ == "__main__":
    rc = main()
    sys.stdout.flush()
    os._exit(rc)                              # callback inputs can hang a normal exit
