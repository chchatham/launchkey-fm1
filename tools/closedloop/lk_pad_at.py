#!/usr/bin/env python3
"""In application mode, does a held pad's changing pressure come out as polyphonic aftertouch on the second port?
    .venv/bin/python -u tools/closedloop/lk_pad_at.py"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import mido
from test_hybrid import Dev, SIM_ENABLE, SIM_SET
from fm1_config import find_midi_port
d = Dev(False)
daw = mido.open_output(find_midi_port("Launchkey", "output", kind="DAW"))
ok = False
try:
    for m in [(0x9F, 0x0C, 0x7F), (0x9F, 0x0B, 0x7F), (0xB6, 0x1D, 2), (0xB6, 0x6C, 2)]:
        daw.send(mido.Message.from_bytes(list(m)))
    time.sleep(0.3)
    d.call(SIM_ENABLE, 1)
    time.sleep(0.3)
    d.log.clear()
    for raw in (0x900, 0xB00, 0xD00, 0xFFF, 0xC00, 0xA00, 0):
        d.call(SIM_SET, 0x08, raw)
        time.sleep(0.12)
    time.sleep(0.2)
    for tag, m in d.log:
        print(" ", tag, m)
    ok = any(tag == "DAW" and m.type == "polytouch" and m.note == 112 for tag, m in d.log)
except Exception as e:
    print("ERROR", repr(e))
finally:
    try: d.call(SIM_ENABLE, 0)
    except Exception as e: print(repr(e))
    daw.send(mido.Message.from_bytes([0x9F, 0x0C, 0x00]))
    time.sleep(0.2)
print("RESULT:", "PASS" if ok else "FAIL")
os._exit(0 if ok else 1)
