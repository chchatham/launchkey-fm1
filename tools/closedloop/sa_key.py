import sys, os, time, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from test_hybrid import Dev, SIM_ENABLE, SIM_SET
S = os.path.dirname(os.path.abspath(__file__))
def stat(f):
    out = subprocess.run(["sox", f, "-n", "stat"], capture_output=True, text=True).stderr
    g = lambda k: float([l for l in out.splitlines() if k in l][0].split()[-1])
    return round(g("RMS     amplitude"), 5), round(g("Rough   frequency"))
def rec(name, secs):
    return subprocess.Popen(["sox", "-q", "-t", "coreaudio", "FM-1", f"{S}/{name}.wav", "trim", "0", str(secs)], stderr=subprocess.DEVNULL)
d = Dev(False)
def ev():
    time.sleep(0.3); r=[(t, str(m).replace(' time=0','')) for t, m in d.log if m.type not in ('sysex','polytouch')]; del d.log[:]; return r
try:
    d.call(SIM_ENABLE, 1); print("enable", ev(), flush=True)
    for cid in (0x00, 0x07, 0x08, 0x0F, 0x48, 0x4A):
        d.call(SIM_SET, cid, 0xE00 if cid < 0x10 else 0xFFF); time.sleep(0.3); d.call(SIM_SET, cid, 0); print(hex(cid), ev(), flush=True)
    p = rec("sa_q", 1.0); p.wait(); print("FM-1 USB audio quiet", stat(f"{S}/sa_q.wav"), flush=True)
    p = rec("sa_k", 2.5); time.sleep(0.8)
    for k in (0x8C, 0x90, 0x93):
        d.call(SIM_SET, k, 0xFFF)
    print("keys", ev(), flush=True)
    p.wait(); print("FM-1 USB audio with keys held (via DIN only)", stat(f"{S}/sa_k.wav"), flush=True)
finally:
    d.call(SIM_ENABLE, 0); print("disable", ev(), flush=True)
os._exit(0)
