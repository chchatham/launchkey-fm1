#!/usr/bin/env python3
"""Lock-out test for the fork's USB > HOST: with the FM-1 on the Mac, set USB to HOST over the editor's MENU_SET
(id 11, value 5) and watch the Mac's USB list. PASS: the FM-1 leaves and comes back by itself (usb_host.c uh_role).
With --restore the USB row is put back to STEREO at the end (HOST no longer remembered).
    tools/tunnel/tunnel.sh pause; .venv/bin/python -u tools/closedloop/fm1_host_escape.py [--restore]"""
import os, sys, time, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import mido
from fm1_config import find_midi_port

def present():
    return '"FM-1"' in subprocess.run(["ioreg", "-l", "-w0", "-p", "IOUSB"], capture_output=True, text=True).stdout or \
           "FM-1@" in subprocess.run(["ioreg", "-p", "IOUSB", "-w0"], capture_output=True, text=True).stdout

def menu_set(v):
    inn, out = find_midi_port("FM-1", "input"), find_midi_port("FM-1", "output")
    got = []
    i = mido.open_input(inn, callback=got.append); o = mido.open_output(out)
    o.send(mido.Message("sysex", data=[0x7D, 0x46, 0x4C, 73, 11, (v + 8192) & 0x7F, (v + 8192) >> 7]))
    time.sleep(0.15)
    r = [list(m.data) for m in got if m.type == "sysex"]
    i.close(); o.close()
    return r

try:
    t0 = time.time(); T = lambda: f"{time.time() - t0:5.1f}s"
    print(T(), "FM-1 present:", present())
    print(T(), "MENU_SET USB = HOST, reply:", menu_set(5))
    seen = None; gone_at = back_at = None
    while time.time() - t0 < 40:
        p = present()
        if p != seen:
            print(T(), "FM-1", "present" if p else "GONE"); seen = p
            if not p and gone_at is None: gone_at = time.time() - t0
            if p and gone_at is not None and back_at is None: back_at = time.time() - t0
        if back_at is not None and time.time() - t0 > back_at + 12: break
        time.sleep(0.25)
    ok = gone_at is not None and back_at is not None and seen
    print("left at", gone_at, "back at", back_at, "still present at the end:", seen)
    if ok and "--restore" in sys.argv:
        time.sleep(1); print(T(), "MENU_SET USB = STEREO, reply:", menu_set(1))
    print("RESULT:", "PASS" if ok else "FAIL")
except Exception as e:
    print("ERROR", repr(e))
os._exit(0)
