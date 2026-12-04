import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from test_hybrid import Dev, SIM_ENABLE, SIM_SET
B=0x08008000
RD = B+0x135D4|1; REAL = B+0x9414|1
d = Dev(False)
try:
    for cid in (0x00, 0x07, 0x08, 0x1E, 0x22, 0x48, 0x4A, 0x8C):
        print(f"id {cid:#04x}: real {d.call(REAL,cid):08x}", end=" ")
        d.call(SIM_ENABLE, 1); time.sleep(0.3)
        a=d.call(RD,cid); d.call(SIM_SET, cid, 0xE00 if cid<0x10 else 0xFFF); b=d.call(RD,cid); time.sleep(0.3); c=d.call(RD,cid)
        d.call(SIM_SET, cid, 0); time.sleep(0.1)
        d.call(SIM_ENABLE, 0); time.sleep(0.3)
        ev=[str(m).replace(' time=0','') for t,m in d.log if m.type in('note_on','control_change') and not (m.type=='control_change' and m.channel==15)]
        del d.log[:]
        print(f"sim idle {a:08x} set {b:08x} later {c:08x}  events {ev}", flush=True)
finally:
    d.call(SIM_ENABLE, 0)
os._exit(0)
