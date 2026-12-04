import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from test_hybrid import Dev, SIM_ENABLE, SIM_SET
d = Dev(False)
def show(tag):
    time.sleep(0.3); print(tag, [(t, str(m).replace(' time=0','')) for t, m in d.log if m.type != 'sysex' and m.type!='polytouch'], flush=True); del d.log[:]
try:
    d.call(SIM_ENABLE, 1); show("enable")
    for cid in (0x00, 0x07, 0x08, 0x09, 0x0F, 0x48, 0x4A, 0x1E, 0x8C, 0x80):
        d.call(SIM_SET, cid, 0xE00 if cid < 0x10 else 0xFFF); time.sleep(0.3)
        d.call(SIM_SET, cid, 0); show(hex(cid))
finally:
    d.call(SIM_ENABLE, 0); show("disable")
os._exit(0)
