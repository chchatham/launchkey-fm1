import sys, os, time, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from test_hybrid import Dev, SIM_ENABLE, SIM_SET
S = os.path.dirname(os.path.abspath(__file__))
def stat(f):
    out = subprocess.run(["sox", f, "-n", "stat"], capture_output=True, text=True).stderr
    g = lambda k: float([l for l in out.splitlines() if k in l][0].split()[-1])
    return round(g("RMS     amplitude"), 5), round(g("Rough   frequency"))
def rec(name, secs, dev=None):
    src = ["-t", "coreaudio", dev] if dev else ["-d"]
    return subprocess.Popen(["sox", "-q"] + src + ["-c", "1", f"{S}/{name}.wav", "trim", "0.2", str(secs)], stderr=subprocess.DEVNULL)
d = Dev(False)
def ev():
    time.sleep(0.3); r=[(t, str(m).replace(' time=0','')) for t, m in d.log if m.type not in ('sysex','polytouch') and not (m.type=='control_change' and m.channel==15)]; del d.log[:]; return r
try:
    d.call(SIM_ENABLE, 1); ev()
    for cid in (0x00, 0x07, 0x08, 0x0F):
        d.call(SIM_SET, cid, 0xE00); time.sleep(0.3); d.call(SIM_SET, cid, 0); print(hex(cid), ev(), flush=True)
    p = rec("n_q", 1.5); p.wait(); print("mic quiet", stat(f"{S}/n_q.wav"), flush=True)
    p = rec("n_k", 3.0); f = rec("n_fm", 3.0, "FM-1"); time.sleep(1.0)
    for k in (0x8C, 0x90, 0x93):
        d.call(SIM_SET, k, 0xFFF)
    print("keys", ev(), flush=True)
    p.wait(); f.wait(); print("mic with keys held", stat(f"{S}/n_k.wav"), " FM-1 USB audio at the same time", stat(f"{S}/n_fm.wav"), flush=True)
finally:
    d.call(SIM_ENABLE, 0); print("disable", ev(), flush=True)
os._exit(0)
