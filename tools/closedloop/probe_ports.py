"""hy_probe.py standalone|neptune : simulated presses/turns, log everything both ports send."""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import mido
from test_hybrid import Dev, SIM_ENABLE, SIM_SET, UP, DOWN, ENC1, ENC8
from fm1_config import ENCODER_BASE_ADDR, FM1_STATE_ADDR
mode = sys.argv[1]
d = Dev(False)
def show(label):
    time.sleep(0.25)
    msgs = [(t, m.hex() if m.type != "sysex" else "sysex " + " ".join(f"{b:02X}" for b in m.data[:8])) for t, m in d.log]
    # collapse display-ready replies
    n_ready = sum(1 for t, x in msgs if x.startswith("sysex 00 20 29 02 13 09"))
    msgs = [x for x in msgs if not x[1].startswith("sysex 00 20 29 02 13 09")]
    print(f"{label}: {msgs}" + (f"  (+{n_ready} display-ready replies)" if n_ready else ""), flush=True)
    del d.log[:]
try:
    print("enc words", [hex(d.peek(ENCODER_BASE_ADDR + 4 * i)) for i in (0, 7)], "state", hex(d.peek(FM1_STATE_ADDR)), flush=True)
    d.call(SIM_ENABLE, 1); show("sim on")
    for name, cid in (("Up", UP), ("Down", DOWN)):
        d.tap(cid); show(f"tap {name}")
    d.turn(ENC1); show("turn enc1"); d.turn(ENC8); show("turn enc8")
    if mode == "neptune":
        for name, cid in (("Settings", 0x1A), ("Arp", 0x1E), ("Scale", 0x42)):
            d.tap(cid); show(f"tap {name}")
        d.call(SIM_SET, 0x00, 0xE00); time.sleep(0.6); d.call(SIM_SET, 0x00, 0); show("pad 1 press+release")
    print("enc words", [hex(d.peek(ENCODER_BASE_ADDR + 4 * i)) for i in (0, 7)], "state", hex(d.peek(FM1_STATE_ADDR)), flush=True)
except Exception as e:
    print("ERROR", repr(e), flush=True)
finally:
    try: d.call(SIM_ENABLE, 0); show("sim off")
    except Exception as e: print("ERROR sim off", repr(e), flush=True)
os._exit(0)
