#!/usr/bin/env python3
"""Ask the FM-1 (JIANT) who it is over USB-MIDI: the editor's INFO query. Prints the reply's text.
    .venv/bin/python -u tools/closedloop/fm1_info.py"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import mido
from fm1_config import find_midi_port
inn, out = find_midi_port("FM-1", "input"), find_midi_port("FM-1", "output")
print("ports:", inn, "|", out)
if not inn or not out:
    print("FM-1 NOT FOUND; inputs:", mido.get_input_names()); os._exit(3)
got = []
i = mido.open_input(inn, callback=got.append)
o = mido.open_output(out)
o.send(mido.Message("sysex", data=[0x7D, 0x46, 0x4C, 0x01]))
time.sleep(1.0)
ok = False
for m in got:
    if m.type == "sysex":
        ok = True
        print("INFO reply:", "".join(chr(b) if 32 <= b < 127 else "." for b in m.data[:70]))
print("RESULT:", "PASS" if ok else "FAIL (no reply)")
os._exit(0 if ok else 1)
