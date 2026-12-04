#!/usr/bin/env python3
"""Experiment: put status picture N into the Launchkey's layer-0 page buffer over the debug SysEx and show it.
    .venv/bin/python -u tools/lkstatus/poke_status.py [N]"""
import os, sys, time
P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
N = os.environ.get("NEPTUNE_DIR") or next((d for d in (os.path.join(P, "..", n) for n in ("NeptuneSoftSynth", "neptune-groovebox")) if os.path.isdir(d)), "")
sys.path.insert(0, os.path.join(N, "tools"))
from nepdbg import Dbg
try:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    img = open(os.path.join(P, "patches/status.bin"), "rb").read()[n * 1024:(n + 1) * 1024]
    d = Dbg()
    fl = lambda: " ".join(f"{b:02x}" for b in d.read_mem(0x2000035C, 20))
    print("encoder word:", hex(d.peek32(0x20008250)), " state:", hex(d.peek32(0x2000F3B0)))
    print("display manager before:", fl())
    buf = d.peek32(0x20000028); print("page buffer at", hex(buf))
    assert 0x20000000 <= buf < 0x20020000
    for i in range(0, 1024, 4): d.poke32(buf + i, int.from_bytes(img[i:i + 4], "little"))
    r = d.call(0x080185C0, 0, 8); print("show(0, 8) ->", hex(r))
    print("display manager after show:", fl())
    time.sleep(2); print("2 s later:", fl())
    print("read back equal:", d.read_mem(buf, 1024) == img)
    d.close()
except Exception as e:
    print("ERROR", repr(e))
os._exit(0)
