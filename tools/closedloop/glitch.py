#!/usr/bin/env python3
"""Record the FM-1's USB audio while it holds notes, and count dropouts and clicks in the recording itself.

    .venv/bin/python -u tools/closedloop/glitch.py OUT.wav [seconds] [channel] [--turn]

The recording is the FM-1's own digital output (not the Mac's speakers), so what it shows is the FM-1's, or the USB
stream's. Dropouts: runs of 6 or more identical samples while the sound is loud (a missing or repeated packet).
Clicks: a sample whose second difference is far beyond its neighbourhood's (a jump in an otherwise smooth wave).
--turn: also send encoder turns through the tunnel the whole time (screen frames flowing, the driver busy).
"""
import array, os, subprocess, sys, time, wave
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import mido
from fm1_config import find_midi_port

out = sys.argv[1]
secs = float(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("-") else 8.0
chan = int(sys.argv[3]) if len(sys.argv) > 3 and not sys.argv[3].startswith("-") else 1
turn = "--turn" in sys.argv
o = mido.open_output(find_midi_port("FM-1", "output"))
p = subprocess.Popen(["sox", "-q", "-t", "coreaudio", "FM-1", "-b", "16", out, "trim", "0", str(secs)], stderr=subprocess.DEVNULL)
time.sleep(0.6)
notes = (48, 55, 64) if chan else (36,)
t0 = time.time()
k = 0
while time.time() - t0 < secs - 1.2:
    if chan:
        if k == 0:
            for n in notes:
                o.send(mido.Message("note_on", channel=chan, note=n, velocity=100))
    else:
        o.send(mido.Message("note_on", channel=0, note=(36, 42, 38, 42)[k % 4], velocity=110))
    if turn:
        o.send(mido.Message("sysex", data=[0x7D, 0x4C, 0x4B, 1, 0xB, 0xF, 0x55 + k % 8, 65 if k % 2 else 63]))
    k += 1
    time.sleep(0.12)
for n in notes:
    o.send(mido.Message("note_off", channel=chan, note=n))
p.wait()
w = wave.open(out)
ch, rate, n = w.getnchannels(), w.getframerate(), w.getnframes()
a = array.array("h", w.readframes(n))
x = a[0::ch]
peak = max(abs(v) for v in x) or 1
def level(lo, hi):
    seg = x[max(0, lo):min(len(x), hi)]
    return max((abs(v) for v in seg), default=0)


# dropouts: runs of identical samples with loud sound on BOTH sides (a note's start or end is not one)
runs, i = [], 1
g = rate // 50
while i < len(x):
    j = i
    while j < len(x) and x[j] == x[i - 1]:
        j += 1
    if j - i >= 5 and abs(x[i - 1]) < 32760:
        if level(i - g, i - 2) > peak // 8 and level(j + 2, j + g) > peak // 8:
            runs.append((i / rate, j - i + 1, x[i - 1]))
    i = max(j, i + 1)
# clicks: a jump far beyond the local wave, with the level the same before and after it (an attack is not one)
d2 = [abs(x[i] - 2 * x[i - 1] + x[i - 2]) for i in range(2, len(x))]
clicks = []
W = rate // 200
for s0 in range(W, len(d2) - 2 * W, W):
    seg = d2[s0:s0 + W]
    m = max(seg)
    at = s0 + seg.index(m)
    med = sorted(d2[at - W:at - 4])[(W - 4) // 2] + 8
    before, after = level(at - 2 * W, at - 8), level(at + 8, at + 2 * W)
    if m > 30 * med and m > peak // 10 and before > peak // 10 and 0.6 < (after + 1) / (before + 1) < 1.6:
        clicks.append((at / rate, m, med))
print("%s: %d Hz, %.1f s, peak %.3f" % (os.path.basename(out), rate, len(x) / rate, peak / 32768))
print("  dropouts (>= 6 equal samples in loud sound): %d %s" % (len(runs), [(round(t, 3), n, v) for t, n, v in runs[:8]]))
print("  clicks (jumps far beyond the local wave): %d %s" % (len(clicks), [(round(t, 3), m, md) for t, m, md in clicks[:8]]))
os._exit(0)
