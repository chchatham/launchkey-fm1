#!/usr/bin/env python3
"""The Mac plays the FM-1's part towards the Launchkey: it sends, byte for byte, what the JIANT fork's Launchkey
driver (external/JIANT-v10.8.73/firmware/src/lk_host.c) sends on the keyboard's second port, and checks the answers.

    .venv/bin/python -u tools/closedloop/lk_as_fm1.py FRAME.syx FRAME.pbm

FRAME.syx / FRAME.pbm: written by the fork's tests/lk_draw_test (the frame's SysEx as lk_event packs it, and its picture).
Checks: the keyboard answers the frame with its "ready"; the picture is in its page buffer; an encoder turn (simulated)
comes back on the second port as a relative step, CC 0x55 on channel 16. Leaves the keyboard out of application mode.
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import mido
from test_hybrid import Dev, SIM_ENABLE, SIM_SET, TURN
from fm1_config import find_midi_port

INIT = [(0x9F, 0x0C, 0x7F), (0x9F, 0x0B, 0x7F), (0xB6, 0x1D, 2), (0xB6, 0x49, 0), (0xB6, 0x4A, 0), (0xB6, 0x1E, 2),
        (0xB6, 0x64, 0), (0xB6, 0x6C, 2), (0xB6, 0x6E, 0), (0xB6, 0x45, 0x7F)]


def main():
    frame = open(sys.argv[1], "rb").read()
    rows = [l.strip() for l in open(sys.argv[2]).read().split("\n")[2:] if l.strip()]
    assert frame[0] == 0xF0 and frame[-1] == 0xF7 and len(frame) == 1225 and len(rows) == 64
    d = Dev(False)
    daw = mido.open_output(find_midi_port("Launchkey", "output", kind="DAW"))
    ok = True
    try:
        for m in INIT:
            daw.send(mido.Message.from_bytes(list(m)))
        time.sleep(0.3)
        d.log.clear()
        t0 = time.time()
        daw.send(mido.Message("sysex", data=list(frame[1:-1])))
        ready = None
        while time.time() - t0 < 1.5 and ready is None:
            for tag, m in list(d.log):
                if tag == "DAW" and m.type == "sysex" and list(m.data) == [0, 0x20, 0x29, 2, 0x13, 9]:
                    ready = time.time() - t0
            time.sleep(0.005)
        print("ready reply:", "after %.0f ms" % (ready * 1000) if ready else "NONE")
        ok &= ready is not None
        time.sleep(0.3)
        print("display manager word 0x2000035C: %08x" % d.peek(0x2000035C))
        buf = d.peek(0x20000028)
        print("page buffer pointer: %08x" % buf)
        raw = b"".join(d.peek(buf + 4 * i).to_bytes(4, "little") for i in range(256))
        want = [[c == "1" for c in r] for r in rows]
        layouts = {
            "rows, msb left": lambda x, y: (raw[y * 16 + x // 8] >> (7 - x % 8)) & 1,
            "rows, lsb left": lambda x, y: (raw[y * 16 + x // 8] >> (x % 8)) & 1,
            "pages, lsb top": lambda x, y: (raw[(y // 8) * 128 + x] >> (y % 8)) & 1,
            "pages, msb top": lambda x, y: (raw[(y // 8) * 128 + x] >> (7 - y % 8)) & 1,
            "columns, lsb top": lambda x, y: (raw[x * 8 + y // 8] >> (y % 8)) & 1,
            "columns, msb top": lambda x, y: (raw[x * 8 + y // 8] >> (7 - y % 8)) & 1,
        }
        best = max((sum(bool(f(x, y)) == want[y][x] for y in range(64) for x in range(128)), n)
                   for n, f in layouts.items())
        lit = sum(bin(b).count("1") for b in raw)
        print("page buffer: %d pixels lit (the picture: %d); best layout '%s': %d of 8192 pixels equal"
              % (lit, sum(map(sum, want)), best[1], best[0]))
        ok &= best[0] == 8192
        d.call(SIM_ENABLE, 1)
        time.sleep(0.3)
        d.log.clear()
        for ph in TURN:
            d.call(SIM_SET, 0x38, ph)
            time.sleep(0.03)
        time.sleep(0.3)
        cc = [(tag, m) for tag, m in d.log if m.type == "control_change"]
        for tag, m in cc[:6]:
            print("  encoder 1 ->", tag, m)
        good = [m for tag, m in cc if tag == "DAW" and m.channel == 15 and m.control == 0x55 and m.value in (63, 65)]
        print("encoder 1 as a relative step on the second port:", "yes (%d)" % len(good) if good else "NO")
        ok &= bool(good)
        for note, col in [(112 + k, c) for k, c in enumerate((5, 9, 13, 21, 37, 45, 53, 3))] + \
                         [(96 + k, c) for k, c in enumerate((7, 11, 15, 23, 39, 47, 55, 1))]:
            daw.send(mido.Message("note_on", channel=0, note=note, velocity=col))   # the pads' lights, as lk_pads
        time.sleep(0.2)
        for cid in (0x00, 0x07, 0x08, 0x0F):            # first and last pad of each row
            d.log.clear()
            d.call(SIM_SET, cid, 0xFFF)
            time.sleep(0.15)
            d.call(SIM_SET, cid, 0)
            time.sleep(0.15)
            ev = [(tag, m) for tag, m in d.log if m.type in ("note_on", "note_off")]
            print("  pad id %#04x ->" % cid, [(tag, m.type, m.channel + 1, m.note, m.velocity) for tag, m in ev][:3])
            on = [m for tag, m in ev if tag == "DAW" and m.type == "note_on" and m.channel == 0 and m.velocity
                  and (m.note & 0x68) == 0x60]
            ok &= bool(on)
        time.sleep(1.0)
        for note in list(range(96, 104)) + list(range(112, 120)):
            daw.send(mido.Message("note_on", channel=0, note=note, velocity=0))
    except Exception as e:                              # noqa: BLE001
        print("ERROR", repr(e))
        ok = False
    finally:
        try:
            d.call(SIM_ENABLE, 0)
        except Exception as e:                          # noqa: BLE001
            print("sim off:", repr(e))
        daw.send(mido.Message.from_bytes([0x9F, 0x0C, 0x00]))
        time.sleep(0.2)
    print("RESULT:", "PASS" if ok else "FAIL")
    os._exit(0 if ok else 1)


main()
