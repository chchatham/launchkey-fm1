#!/usr/bin/env python3
"""The Mac as a relay between the Launchkey and an FM-1 running the JIANT Launchkey fork ("the tunnel").

The FM-1 stays an ordinary USB device. Everything the Launchkey sends goes to the FM-1 wrapped in a small SysEx; the
driver's output (connect messages, pad lights, screen frames) comes back and goes to the Launchkey's second port. The
driver on the FM-1 then behaves as with the Launchkey on its own USB host port, except for the USB host link itself.

    .venv/bin/python -u tools/closedloop/lk_tunnel.py                 relay until Ctrl-C (play by hand)
    .venv/bin/python -u tools/closedloop/lk_tunnel.py --test OUTDIR   a scripted check with the Launchkey's simulated input

Wire format (lk_host.c): to the FM-1  F0 7D 4C 4B 7F 01 F7 on / 7F 00 off / 7E screen ready / c h l d1 d2 a message of
cable c, status h << 4 | l.  From the FM-1  F0 7D 4C 4B h l d1 d2 F7 a message for the second port; a Novation SysEx
(00 20 29 ..) is the screen frame, passed on as it is.
"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import mido
from test_hybrid import Dev, SIM_ENABLE, SIM_SET, TURN
from fm1_config import find_midi_port

HEAD = [0x7D, 0x4C, 0x4B]


class Tunnel(Dev):
    def __init__(self):
        self.n = {"keys": 0, "daw": 0, "ready": 0, "cmd": 0, "frame": 0}
        self.frames, self.cmds, self.ed = [], [], []
        self.fm1_out = mido.open_output(find_midi_port("FM-1", "output"))
        self.daw_out = mido.open_output(find_midi_port("Launchkey", "output", kind="DAW"))
        super().__init__(False)
        self.fm1_in = mido.open_input(find_midi_port("FM-1", "input"), callback=self._from_fm1)

    def _cb(self, tag):                                 # everything the Launchkey sends
        inner = super()._cb(tag)

        def f(m):
            inner(m)                                    # (the debug replies, the log)
            if m.type in ("clock", "active_sensing", "start", "stop", "continue"):
                return
            if m.type == "sysex":
                if tag == "DAW" and list(m.data[:5]) == [0, 0x20, 0x29, 2, 0x13]:
                    self.n["ready"] += 1
                    self.fm1_out.send(mido.Message("sysex", data=HEAD + [0x7E]))
                return
            b = m.bytes()
            if len(b) < 2 or b[0] < 0x80 or b[0] >= 0xF0:
                return
            self.n["daw" if tag == "DAW" else "keys"] += 1
            self.fm1_out.send(mido.Message("sysex", data=HEAD + [1 if tag == "DAW" else 0, b[0] >> 4, b[0] & 15,
                                                                 b[1], b[2] if len(b) > 2 else 0]))
        return f

    def _from_fm1(self, m):
        if m.type != "sysex":
            return
        d = list(m.data)
        if d[:3] == [0x7D, 0x46, 0x4C]:                   # the editor protocol's replies (track queries)
            self.ed.append(d[3:])
            return
        if d[:3] == HEAD and len(d) == 7:
            self.n["cmd"] += 1
            st = d[3] << 4 | d[4]
            self.cmds.append((st, d[5], d[6]))
            self.daw_out.send(mido.Message.from_bytes([st, d[5], d[6]]))
        elif d[:3] == [0, 0x20, 0x29]:
            self.n["frame"] += 1
            if len(d) == 7 + 1216:
                self.frames.append(bytes(d[7:]))
            self.daw_out.send(m)

    def start(self):
        self.fm1_out.send(mido.Message("sysex", data=HEAD + [0x7F, 1]))

    def stop(self):
        self.fm1_out.send(mido.Message("sysex", data=HEAD + [0x7F, 0]))
        time.sleep(0.1)
        self.daw_out.send(mido.Message.from_bytes([0x9F, 0x0C, 0x00]))   # the Launchkey out of application mode
        time.sleep(0.2)


def frame_png(fr, path):                               # (a PGM, 4x: no imaging library needed)
    path = path[:-4] + ".pgm" if path.endswith(".png") else path
    rows = []
    for y in range(64):
        row = bytearray()
        for x in range(128):
            v = 235 if (fr[y * 19 + x // 7] >> (6 - x % 7)) & 1 else 0
            row += bytes([v, v, v, 0])
        rows += [bytes(row)] * 3 + [bytes(len(row))]
    with open(path, "wb") as f:
        f.write(b"P5\n512 256\n255\n" + b"".join(rows))


def rms(path):
    out = subprocess.run(["sox", path, "-n", "stat"], capture_output=True, text=True).stderr
    for ln in out.splitlines():
        if "RMS     amplitude" in ln:
            return float(ln.split()[-1])
    return -1.0


def record(path, secs):
    return subprocess.Popen(["sox", "-q", "-t", "coreaudio", "FM-1", path, "trim", "0", str(secs)],
                            stderr=subprocess.DEVNULL)


def tap(t, cid, hold=0.25, raw=0xFFF):
    t.call(SIM_SET, cid, raw)
    time.sleep(hold)
    t.call(SIM_SET, cid, 0)
    time.sleep(0.15)


def tracks(t, select=None):
    """the editor's TRACK command: -> (selected, [engine per track]); select: a track to select first"""
    del t.ed[:]
    t.fm1_out.send(mido.Message("sysex", data=[0x7D, 0x46, 0x4C, 27] + ([select] if select is not None else [])))
    end = time.time() + 1.5
    while time.time() < end:
        for r in list(t.ed):
            if r and r[0] == 27 and len(r) >= 3:
                n = r[2]
                return r[1], [r[3 + 6 * i] for i in range(n)]   # per track: engine, preset, level v14 (2), mute, armed
        time.sleep(0.02)
    return None, []


def chords(outdir):
    os.makedirs(outdir, exist_ok=True)
    t = Tunnel()
    ok = True
    sel0 = None

    def check(c, what):
        nonlocal ok
        print(("ok   " if c else "FAIL ") + what, flush=True)
        ok &= bool(c)

    def shot(name):
        time.sleep(0.35)
        if t.frames:
            frame_png(t.frames[-1], os.path.join(outdir, name + ".png"))

    def bank():
        t.fm1_out.send(mido.Message("sysex", data=HEAD + [1, 0xB, 0, 52, 127]))
        time.sleep(0.4)

    def audio(name, secs, fn):
        p = record(os.path.join(outdir, name + ".wav"), secs)
        time.sleep(0.4)
        fn()
        p.wait()
        return rms(os.path.join(outdir, name + ".wav"))

    try:
        sel0, eng = tracks(t)
        print("selected track %s, engines %s" % (sel0, eng), flush=True)
        synth = next((i for i, e in enumerate(eng) if e != 10 and i < 4), None)
        check(synth is not None, "a synth track exists (T%s)" % (None if synth is None else synth + 1))
        tracks(t, synth)
        t.start()
        time.sleep(1.5)
        t.call(SIM_ENABLE, 1)
        time.sleep(0.5)
        shot("1-synth-track")
        for k in range(8):                              # round the views, a picture of each
            bank()
            shot("2-view-%d" % k)

        def pad_view():                                 # the pad view's dotted line across row 52
            fr = t.frames[-1]
            return all((fr[52 * 19 + x // 7] >> (6 - x % 7)) & 1 for x in range(0, 128, 2))
        for k in range(8):
            if pad_view():
                break
            bank()
            time.sleep(0.3)
        check(pad_view(), "the pad view is up")
        q = audio("quiet", 1.0, lambda: None)
        a = audio("hard", 2.5, lambda: tap(t, 0x08, hold=1.0, raw=0xFFF))
        b = audio("soft", 2.5, lambda: tap(t, 0x0C, hold=1.5, raw=0x600))
        c = audio("top", 2.5, lambda: tap(t, 0x02, hold=1.5, raw=0x600))
        print("FM-1 audio RMS: quiet %.5f, hard hit %.5f, soft hit %.5f, top row %.5f" % (q, a, b, c), flush=True)
        check(a > 4 * max(q, 0.0005), "a chord pad made sound")
        check(b > 4 * max(q, 0.0005) and c > 4 * max(q, 0.0005), "soft hits and the top row sound too")
        for k in (0x8C, 0x90, 0x93):                    # three keys held, then a pad held over a second: a capture
            t.call(SIM_SET, k, 0xFFF)
            time.sleep(0.05)
        t.call(SIM_SET, 0x0A, 0xFFF)
        time.sleep(0.6)
        shot("3-capture-counting")
        time.sleep(0.9)
        shot("4-capture-done")
        t.call(SIM_SET, 0x0A, 0)
        for k in (0x8C, 0x90, 0x93):
            t.call(SIM_SET, k, 0)
        time.sleep(1.8)
        shot("5-after-capture")
        d = audio("captured", 2.0, lambda: tap(t, 0x0A, hold=1.0))
        print("the captured pad's sound: RMS %.5f" % d, flush=True)
        check(d > 4 * max(q, 0.0005), "the captured pad plays")
        for _ in range(6):                              # encoder 8, right: RESET (eight clicks)
            for ph in TURN:
                t.call(SIM_SET, 0x3F, ph)
                time.sleep(0.02)
        time.sleep(0.5)
        shot("6-after-reset")
        print("counts at the end:", t.n, flush=True)
    except Exception as e:                              # noqa: BLE001
        print("ERROR", repr(e), flush=True)
        ok = False
    finally:
        try:
            t.call(SIM_ENABLE, 0)
        except Exception as e:                          # noqa: BLE001
            print("sim off:", repr(e))
        t.stop()
        if sel0 is not None:
            tracks(t, sel0)
    print("RESULT:", "PASS" if ok else "FAIL")
    os._exit(0 if ok else 1)


def envelope(path, win_ms=5):
    """the recording's peak in each win_ms window, 0 .. 1 (no numpy: sox to 16-bit mono, the wave module)"""
    import array, wave
    mono = path[:-4] + "-m.wav"
    subprocess.run(["sox", path, "-b", "16", "-c", "1", mono], check=True, stderr=subprocess.DEVNULL)
    w = wave.open(mono)
    a = array.array("h", w.readframes(w.getnframes()))
    n = w.getframerate() * win_ms // 1000
    return [max(abs(x) for x in a[i:i + n]) / 32768.0 for i in range(0, len(a) - n, n)], win_ms, a, w.getframerate()


def onsets(env, win_ms, floor=0.01):
    """times (ms) where the level jumps: over twice the last 30 ms's lowest and over the floor, 40 ms apart at least"""
    out, last = [], -1000
    for i in range(6, len(env)):
        lo = min(env[i - 6:i])
        if env[i] > floor and env[i] > 2.0 * lo + 0.005 and (i * win_ms - last) >= 40:
            out.append(i * win_ms)
            last = i * win_ms
    return out


def ring_ms(env, win_ms, frac=0.1):
    """how long the sound stays over frac of its peak"""
    pk = max(env) if env else 0
    idx = [i for i, v in enumerate(env) if v > pk * frac]
    return (idx[-1] - idx[0]) * win_ms if idx else 0


def zero_rate(a, rate, t0_ms, t1_ms):
    """zero crossings a second between two times: a rough pitch"""
    seg = a[rate * t0_ms // 1000: rate * t1_ms // 1000]
    z = sum(1 for i in range(1, len(seg)) if (seg[i - 1] < 0) != (seg[i] < 0))
    return z * 1000.0 / max(1, t1_ms - t0_ms) / 2


def pressure(outdir):
    """drum pads pressed into, chord pads' strum and pressure modes: measured on the FM-1's own audio"""
    os.makedirs(outdir, exist_ok=True)
    t = Tunnel()
    ok = True
    sel0 = None

    def check(c, what):
        nonlocal ok
        print(("ok   " if c else "FAIL ") + what, flush=True)
        ok &= bool(c)

    def play(name, secs, steps):
        """record secs; steps: [(delay s, control id, raw)]"""
        path = os.path.join(outdir, name + ".wav")
        p = record(path, secs)
        time.sleep(0.5)
        for dly, cid, raw in steps:
            time.sleep(dly)
            t.call(SIM_SET, cid, raw)
        p.wait()
        time.sleep(0.2)
        return envelope(path)

    def bank():
        t.fm1_out.send(mido.Message("sysex", data=HEAD + [1, 0xB, 0, 52, 127]))
        time.sleep(0.4)

    def pad_view():
        fr = t.frames[-1]
        return all((fr[52 * 19 + x // 7] >> (6 - x % 7)) & 1 for x in range(0, 128, 2))

    try:
        sel0, eng = tracks(t)
        drum = next((i for i, e in enumerate(eng) if e == 10 and i < 4), None)
        synth = next((i for i, e in enumerate(eng) if e != 10 and i < 4), None)
        print("engines %s: drum T%s, synth T%s" % (eng, drum + 1, synth + 1), flush=True)
        tracks(t, drum)
        t.start()
        time.sleep(1.5)
        t.call(SIM_ENABLE, 1)
        time.sleep(0.5)
        subprocess.run(["imagesnap", "-q", "-w", "1.5", os.path.join(outdir, "camera-drum-pads.jpg")])
        # --- the drum pads: a tap, then the same pad held and pressed in ---
        LIGHT, HARD = 0x780, 0xFFF
        for lane, name in ((3, "hat-closed"), (4, "hat-open"), (0, "kick"), (5, "tom"), (1, "snare"), (7, "bell")):
            cid = 0x08 + lane
            # (the simulated pad's pressure is full the moment it is down: the open hat's reference is a light touch)
            e1, w, a1, r1 = play(name + "-tap", 2.2, [(0, cid, 0x300 if name == "hat-open" else HARD), (0.06, cid, 0)])
            e2, w, a2, r2 = play(name + "-press", 2.2, [(0, cid, HARD), (1.2, cid, 0)])
            o1, o2 = onsets(e1, w), onsets(e2, w)
            print("%-10s tap: ring %4d ms, peak %.3f, hits %d | pressed: ring %4d ms, peak %.3f, hits %d" %
                  (name, ring_ms(e1, w), max(e1), len(o1), ring_ms(e2, w), max(e2), len(o2)), flush=True)
            if name == "hat-closed":
                check(len(o1) == 1 and ring_ms(e1, w) < 60, "closed hat tapped: one short tick")
                check(len(o2) >= 2 and ring_ms(e2, w) > 3 * ring_ms(e1, w), "closed hat held and pressed: the open hat sounds")
            if name == "hat-open":
                check(ring_ms(e2, w) < 0.85 * ring_ms(e1, w), "open hat: pressing in shortens it (closes)")
            if name == "snare":
                gaps = [o2[i + 1] - o2[i] for i in range(len(o2) - 1)]
                print("           roll gaps (ms):", gaps[:12], flush=True)
                check(len(o1) == 1 and len(o2) >= 5, "snare: a tap is one hit, held and pressed is a roll (%d hits)" % len(o2))
            if name == "tom" and o1 and o2:
                z1 = zero_rate(a1, r1, o1[0] + 150, o1[0] + 300)
                z2 = zero_rate(a2, r2, o2[0] + 150, o2[0] + 300)
                print("           pitch about %.0f Hz tapped, %.0f Hz pressed" % (z1, z2), flush=True)
                check(z2 < 0.85 * z1, "tom: pressing in drops its pitch")
            if name == "kick":
                import math
                def rms_of(a, r, o):
                    seg = a[r * o // 1000: r * (o + 250) // 1000]
                    return math.sqrt(sum(x * x for x in seg) / max(1, len(seg))) / 32768
                if o1 and o2:
                    k1, k2 = rms_of(a1, r1, o1[0]), rms_of(a2, r2, o2[0])
                    print("           first 250 ms RMS %.4f tapped, %.4f pressed" % (k1, k2), flush=True)
                    check(k2 > 1.15 * k1, "kick: pressing in drives it (denser, louder body)")
        # --- the chord pads ---
        tracks(t, synth)
        time.sleep(0.6)
        for k in range(8):
            if pad_view():
                break
            bank()
        check(pad_view(), "the pad view is up on the synth track")
        t.fm1_out.send(mido.Message("sysex", data=HEAD + [1, 0xB, 0xF, 0x55, 61]))   # TONE for the strum checks
        time.sleep(0.3)
        subprocess.run(["imagesnap", "-q", "-w", "1.5", os.path.join(outdir, "camera-chord-pads.jpg")])
        # a control for the measurements below: the same chord from three keys struck together (no pad, no strum)
        e0, w, _, _ = play("control-keys", 2.0, [(0, 0x8C, HARD), (0, 0x90, HARD), (0, 0x93, HARD), (0.8, 0x8C, 0),
                                                 (0, 0x90, 0), (0, 0x93, 0)])
        print("control (3 keys at once): onsets %s" % onsets(e0, w), flush=True)
        def strum(name, cid, raw):                      # a hit; the velocity the Launchkey really sent; the spread heard
            del t.log[:]
            e, w, _, _ = play(name, 2.5, [(0, cid, raw), (1.4, cid, 0)])
            vel = next((m.velocity for tag, m in t.log if tag == "DAW" and m.type == "note_on" and m.velocity), 0)
            o = onsets(e, w)
            want = 0 if vel >= 100 else (100 - vel) * 3 // 2 * 2      # three notes: two steps of (100 - vel) * 3 / 2
            got = o[-1] - o[0] if len(o) > 1 else 0
            print("%s: velocity %d, onsets %s: spread %d ms, by design %d ms" % (name, vel, o, got, want), flush=True)
            return vel, got, want
        for name, cid, raw in (("chord-a", 0x08, HARD), ("chord-b", 0x09, 0x560), ("chord-c", 0x0A, 0x300)):
            vel, got, want = strum(name, cid, raw)
            if vel >= 100:                              # (this patch's beating reads as a second attack: see the control)
                print("   (a block chord by design; compare the control's onsets)", flush=True)
            else:
                check(abs(got - want) <= 45, "%s: the strum's spread follows the hit's velocity" % name)
        def enc1(step):                                 # encoder 1 as the Launchkey sends it: one relative step
            t.fm1_out.send(mido.Message("sysex", data=HEAD + [1, 0xB, 0xF, 0x55, 64 + step]))
            time.sleep(0.15)
        enc1(-1), enc1(-1), enc1(-1)                    # (wherever it was: TONE)
        for mode, name in ((1, "restrum"), (2, "rhythm")):
            enc1(+1)
            time.sleep(0.5)
            frame_png(t.frames[-1], os.path.join(outdir, "mode-%s.png" % name))
            if mode == 1:
                e, w, _, _ = play(name, 4.0, [(0, 0x08, HARD), (0.6, 0x08, 0x500), (0.6, 0x08, HARD), (0.6, 0x08, 0x500),
                                              (0.6, 0x08, HARD), (0.6, 0x08, 0)])
                o = onsets(e, w)
                print("RESTRUM onsets (ms):", o, flush=True)
                first = o[0] if o else 0
                near = lambda ms: any(abs(x - first - ms) < 90 for x in o)
                quiet = not any(700 < x - first < 1150 for x in o)
                check(near(1200) and near(2400), "RESTRUM: struck again at each of the two presses (1.2 s and 2.4 s on)")
                check(quiet, "RESTRUM: nothing struck while the pad was only eased off")
            else:
                e, w, _, _ = play(name, 4.0, [(0, 0x08, HARD), (2.8, 0x08, 0)])
                o = onsets(e, w)
                gaps = [o[i + 1] - o[i] for i in range(len(o) - 1)]
                print("RHYTHM onsets (ms):", o, "gaps", gaps, flush=True)
                check(len(o) >= 5, "RHYTHM: a held, pressed pad keeps playing in time (%d attacks)" % len(o))
        enc1(-1), enc1(-1), enc1(-1)                    # back to TONE
        time.sleep(0.5)
        frame_png(t.frames[-1], os.path.join(outdir, "mode-back.png"))
    except Exception as e:                              # noqa: BLE001
        import traceback
        traceback.print_exc()
        ok = False
    finally:
        try:
            t.call(SIM_ENABLE, 0)
        except Exception as e:                          # noqa: BLE001
            print("sim off:", repr(e))
        t.stop()
        if sel0 is not None:
            tracks(t, sel0)
    print("RESULT:", "PASS" if ok else "FAIL")
    os._exit(0 if ok else 1)


def expand(outdir):
    """the EXPAND view: each freed constant at 0, at its top, and at 0 again, measured on the FM-1's audio"""
    import math
    os.makedirs(outdir, exist_ok=True)
    t = Tunnel()
    ok = True
    sel0 = None

    def check(c, what):
        nonlocal ok
        print(("ok   " if c else "FAIL ") + what, flush=True)
        ok &= bool(c)

    def enc(k, steps):                                  # encoder k (0..7), relative steps, as the Launchkey sends them
        while steps:
            d = max(-60, min(60, steps))
            t.fm1_out.send(mido.Message("sysex", data=HEAD + [1, 0xB, 0xF, 0x55 + k, 64 + d]))
            steps -= d
            time.sleep(0.12)

    chan = [0]

    def hit(name, note, secs=1.8, hold=0.06):           # a note straight from the Mac to the FM-1 (no pad, no pressure)
        path = os.path.join(outdir, name + ".wav")
        p = record(path, secs)
        time.sleep(0.5)
        t.fm1_out.send(mido.Message("note_on", channel=chan[0], note=note, velocity=110))
        time.sleep(hold)
        t.fm1_out.send(mido.Message("note_off", channel=chan[0], note=note))
        p.wait()
        time.sleep(0.15)
        env, w, a, r = envelope(path)
        o = onsets(env, w, floor=0.004)
        t0 = o[0] if o else 400
        seg = a[r * t0 // 1000: r * (t0 + 300) // 1000]
        e = math.sqrt(sum(x * x for x in seg) / max(1, len(seg))) / 32768
        return {"ring": ring_ms(env, w), "rms": e, "zc": zero_rate(a, r, t0 + 20, t0 + 120), "zc_late": zero_rate(a, r, t0 + 120, t0 + 280)}

    def show(tag, m):
        print("   %-18s ring %4d ms  rms %.4f  pitch-ish %5.0f Hz early, %5.0f Hz later" % (tag, m["ring"], m["rms"], m["zc"], m["zc_late"]), flush=True)

    def differs(a, b, key, ratio):
        lo, hi = sorted((a[key], b[key]))
        return hi > ratio * max(lo, 1e-6)

    try:
        sel0, eng = tracks(t)
        drum = next((i for i, e in enumerate(eng) if e == 10 and i < 4), None)
        fm = next((i for i, e in enumerate(eng) if e == 12 and i < 4), None)
        print("engines %s: drum T%s, FM6 T%s" % (eng, drum + 1, None if fm is None else fm + 1), flush=True)
        tracks(t, drum)
        t.start()
        time.sleep(1.5)
        t.call(SIM_ENABLE, 1)
        time.sleep(0.6)
        t.fm1_out.send(mido.Message("sysex", data=HEAD + [1, 0xB, 0, 51, 127]))   # one view back from the first: EXPAND
        time.sleep(0.6)
        for k in range(4):
            enc(k, -127)                                # (whatever was there, and the simulation's tick: 0)
        time.sleep(0.4)
        frame_png(t.frames[-1], os.path.join(outdir, "expand-drum.png"))
        # each control on the sound that shows it: the pad's control id, what must change, by how much at least
        chan[0] = drum
        plan = [(2, "DRIVE", "kick", 36, "rms", 1.25), (1, "SWEEP", "kick", 36, "zc_late", 1.2),
                (3, "NOISE Q", "snare", 38, "zc", 1.08), (0, "FM RATIO", "tom", 45, "zc", 1.1),
                (0, "FM RATIO", "rim", 37, "zc", 1.1), (0, "FM RATIO", "bell", 56, "zc", 1.1)]
        for k, name, snd, cid, key, ratio in plan:
            base = hit("%s-0" % name.replace(" ", ""), cid)
            enc(k, 127)
            top = hit("%s-127" % name.replace(" ", ""), cid)
            enc(k, -127)
            back = hit("%s-back" % name.replace(" ", ""), cid)
            print("%s on the %s:" % (name, snd), flush=True)
            show("as built", base), show("at the top", top), show("back at 0", back)
            ch = differs(base, top, key, ratio) or differs(base, top, "ring", 1.3) or differs(base, top, "rms", 1.25)
            if name == "FM RATIO":                      # (only sounds with an FM wave have a ratio to move)
                print("   -> %s" % ("changes it" if ch else "no change on this sound"), flush=True)
                fmr = locals().get("fmr", False) or ch
            else:
                check(ch, "%s changes the %s" % (name, snd))
            check(not differs(base, back, "rms", 1.12) and abs(base["ring"] - back["ring"]) <= max(15, base["ring"] // 4),
                  "%s at 0 again: as built" % name)
        check(fmr, "FM RATIO changes at least one of the kit's sounds")
        if fm is not None:
            chan[0] = fm
            tracks(t, fm)
            time.sleep(0.8)
            enc(0, -127)
            time.sleep(0.4)
            frame_png(t.frames[-1], os.path.join(outdir, "expand-fm6.png"))
            base = hit("fm-0", 60, secs=2.0, hold=0.8)
            enc(0, 50)
            mid = hit("fm-50", 60, secs=2.0, hold=0.8)
            enc(0, 77)
            top = hit("fm-127", 60, secs=2.0, hold=0.8)
            enc(0, -127)
            back = hit("fm-back", 60, secs=2.0, hold=0.8)
            print("MOD DETUNE on the FM6 track (one key):", flush=True)
            show("as built", base), show("at 50", mid), show("at 127 (octave)", top), show("back at 0", back)
            check(differs(base, top, "zc", 1.08) or differs(base, top, "zc_late", 1.08) or differs(base, top, "rms", 1.12),
                  "MOD DETUNE changes the FM sound (how much depends on the patch's modulation depth)")
            check(not differs(base, back, "rms", 1.12), "MOD DETUNE at 0 again: as built")
    except Exception:                                   # noqa: BLE001
        import traceback
        traceback.print_exc()
        ok = False
    finally:
        try:
            t.call(SIM_ENABLE, 0)
        except Exception as e:                          # noqa: BLE001
            print("sim off:", repr(e))
        t.stop()
        if sel0 is not None:
            tracks(t, sel0)
    print("RESULT:", "PASS" if ok else "FAIL")
    os._exit(0 if ok else 1)


def test(outdir):
    os.makedirs(outdir, exist_ok=True)
    t = Tunnel()
    ok = True

    def check(c, what):
        nonlocal ok
        print(("ok   " if c else "FAIL ") + what, flush=True)
        ok &= bool(c)

    def shot(name):
        if t.frames:
            frame_png(t.frames[-1], os.path.join(outdir, name + ".png"))

    try:
        t.start()
        time.sleep(2.0)
        print("counts after start:", t.n, flush=True)
        check(t.n["cmd"] >= 10, "the driver's connect messages came back (%d)" % t.n["cmd"])
        check((0x9F, 0x0C, 0x7F) in t.cmds and (0xB6, 0x45, 0x7F) in t.cmds, "they are the expected ones")
        check(len(t.frames) >= 1, "a screen frame of the right size came (%d)" % len(t.frames))
        check(t.n["ready"] >= 1, "the Launchkey answered the frame with its ready (%d)" % t.n["ready"])
        shot("1-start")
        t.call(SIM_ENABLE, 1)
        time.sleep(0.5)
        nf = len(t.frames)
        for ph in TURN:                                 # encoder 1, a few steps
            t.call(SIM_SET, 0x38, ph)
            time.sleep(0.03)
        time.sleep(0.8)
        check(len(t.frames) > nf, "turning encoder 1 redrew the screen")
        shot("2-encoder1")
        p = record(os.path.join(outdir, "quiet.wav"), 1.0)
        p.wait()
        q = rms(os.path.join(outdir, "quiet.wav"))
        p = record(os.path.join(outdir, "pad.wav"), 2.0)
        time.sleep(0.4)
        tap(t, 0x08, hold=0.8)                          # the first pad of the bottom row
        p.wait()
        a = rms(os.path.join(outdir, "pad.wav"))
        print("FM-1 audio RMS: quiet %.5f, pad %.5f" % (q, a), flush=True)
        check(a > 4 * max(q, 0.0005), "a pad made sound on the FM-1")
        nf = len(t.frames)
        for cc in (52, 52, 52, 52, 52, 52, 52):         # the encoder-bank button, as the Launchkey sends it: every view
            t.fm1_out.send(mido.Message("sysex", data=HEAD + [1, 0xB, 0, cc, 127]))
            time.sleep(0.5)
            shot("3-view-%d" % (len(t.frames)))
        check(len(t.frames) > nf, "the bank button changed the view")
        t.call(SIM_SET, 0x08, 0xFFF)                    # a pad held: the pad view shows it
        time.sleep(0.5)
        shot("4-pad-held")
        t.call(SIM_SET, 0x08, 0)
        time.sleep(0.3)
        print("counts at the end:", t.n, flush=True)
    except Exception as e:                              # noqa: BLE001
        print("ERROR", repr(e), flush=True)
        ok = False
    finally:
        try:
            t.call(SIM_ENABLE, 0)
        except Exception as e:                          # noqa: BLE001
            print("sim off:", repr(e))
        t.stop()
    print("RESULT:", "PASS" if ok else "FAIL")
    os._exit(0 if ok else 1)


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--test":
        test(sys.argv[2])
    if len(sys.argv) > 2 and sys.argv[1] == "--chords":
        chords(sys.argv[2])
    if len(sys.argv) > 2 and sys.argv[1] == "--expand":
        expand(sys.argv[2])
    if len(sys.argv) > 2 and sys.argv[1] == "--pressure":
        pressure(sys.argv[2])
    t = Tunnel()
    t.start()
    print("tunnel on; Ctrl-C to stop", flush=True)
    import signal
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        while True:
            time.sleep(2)
            t.start()                                   # (again and again: an FM-1 switched on later joins in)
            print(t.n, flush=True)
    except KeyboardInterrupt:
        pass
    t.stop()
    os._exit(0)


main()
