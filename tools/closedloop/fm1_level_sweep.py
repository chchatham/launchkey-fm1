"""Hold a chord on the FM-1, switch the Launchkey to bank 2 (FX/MIX) with simulated Up presses, turn
encoder 5 (LEVEL, CC 7) down then up with simulated turns, forward ONLY CC 7 from the Launchkey to the
FM-1, and record the FM-1's USB audio at each stage."""
import sys, os, time, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import mido
from test_hybrid import Dev, SIM_ENABLE, SIM_SET, UP, DOWN
from fm1_config import FM1_STATE_ADDR
S = os.path.dirname(os.path.abspath(__file__))
def rec(name, secs=1.0):
    f = f"{S}/{name}.wav"
    subprocess.run(["sox", "-q", "-t", "coreaudio", "FM-1", "-c", "1", f, "trim", "0", str(secs)], capture_output=True)
    out = subprocess.run(["sox", f, "-n", "stat"], capture_output=True, text=True).stderr
    return round(float([l for l in out.splitlines() if "RMS     amplitude" in l][0].split()[-1]), 5)
fm = mido.open_output([n for n in mido.get_output_names() if "FM-1" in n][0])
d = Dev(False)
sent = []
def pump():
    for tag, m in d.log:
        if tag == "MIDI" and m.type == "control_change" and m.channel == 0 and m.control == 7:
            fm.send(m); sent.append(m.value)
    del d.log[:]
def turn(cid, seq, n):
    for i in range(n):
        d.call(SIM_SET, cid, seq[i % 4]); time.sleep(0.012)
        if i % 8 == 0: pump()
    time.sleep(0.1); pump()
NOTES = (60, 64, 67)
try:
    d.call(SIM_ENABLE, 1); time.sleep(0.3)
    d.tap(UP); d.tap(UP); del d.log[:]
    print("bank byte", (d.peek(FM1_STATE_ADDR) >> 8) & 0xFF, flush=True)
    def strike(name):
        import threading
        res = {}
        t = threading.Thread(target=lambda: res.setdefault("v", rec(name, 1.2))); t.start()
        time.sleep(0.35)
        for n in NOTES: fm.send(mido.Message("note_on", note=n, velocity=120, channel=0))
        time.sleep(0.6)
        for n in NOTES: fm.send(mido.Message("note_off", note=n, channel=0))
        t.join(); time.sleep(0.8)
        return res["v"]
    print("chord struck, level as left (127): rms", strike("t0"), flush=True)
    turn(0x3C, (0, 2, 3, 1), 400); print("encoder turned down: CC7", sent[:2], "...", sent[-2:], " chord rms", strike("t1"), flush=True); del sent[:]
    turn(0x3C, (0, 1, 3, 2), 180); print("encoder turned part up: CC7", sent[:2], "...", sent[-2:], " chord rms", strike("t2"), flush=True); del sent[:]
    turn(0x3C, (0, 1, 3, 2), 400); print("encoder turned full up: CC7", sent[:2], "...", sent[-2:], " chord rms", strike("t3"), flush=True)
except Exception as e:
    print("ERROR", repr(e), flush=True)
finally:
    try:
        d.tap(UP)                       # bank 2 -> 0
        print("bank byte at end", (d.peek(FM1_STATE_ADDR) >> 8) & 0xFF, flush=True)
        d.call(SIM_ENABLE, 0)
    except Exception as e: print("ERROR cleanup", repr(e), flush=True)
os._exit(0)
