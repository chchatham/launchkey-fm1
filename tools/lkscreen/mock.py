#!/usr/bin/env python3
"""Mock-up of the Launchkey OLED (128x64, 1 bit) as JIANT would draw it: JIANT's own 5x7 pixel face
(external/JIANT-v10.8.73/tools/gen_px_font.py), Neptune's spatial layout (encoders 1-4 over 5-8).
Design aid only: not firmware.   mock.py OUT.png"""
import sys, os
from PIL import Image
J = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../external/JIANT-v10.8.73/tools")
sys.path.insert(0, J)
import gen_px_font as F
W, H = 128, 64

def abbr(s, n=5):
    s = s.replace(" ", "")
    if len(s) <= n: return s
    out = list(s)
    i = len(out) - 1
    while len(out) > n and i > 0:              # drop vowels from the end, never the first letter
        if out[i] in "AEIOU": del out[i]
        i -= 1
    return "".join(out)[:n]

class Scr:
    def __init__(self): self.p = [[0] * W for _ in range(H)]
    def px(self, x, y, v=1):
        if 0 <= x < W and 0 <= y < H: self.p[y][x] = v
    def text(self, x, y, s, inv=False):
        for ch in s:
            rows = F.G.get(ch, F.G.get(ch.upper(), []))
            for r, row in enumerate(rows):
                for c, b in enumerate(row):
                    if b == "#": self.px(x + c, y + r, 0 if inv else 1)
            x += F.PITCH
        return x
    def fill(self, x0, y0, x1, y1, v=1):
        for y in range(y0, y1):
            for x in range(x0, x1): self.px(x, y, v)
    def cell(self, col, top, label, value, frac, hot=False):
        x = col * 32
        if hot: self.fill(x, top, x + 31, top + 21)
        self.text(x + 1, top + 1, abbr(label), inv=hot)
        self.text(x + 1, top + 10, value[:5], inv=hot)
        w = round(frac * 29)
        for i in range(29): self.px(x + 1 + i, top + 19, (0 if hot else 1) if (i < w or i % 3 == 0) else (1 if hot else 0))
        if w: self.fill(x + 1, top + 19, x + 1 + w, top + 20, 0 if hot else 1)

def screen(track, engine, page, cells, foot, hot=None):
    s = Scr()
    s.fill(0, 0, W, 9)
    s.text(1, 1, f"T{track} {engine}", inv=True)
    s.text(W - 1 - 6 * len(page), 1, page, inv=True)
    for i, (lab, val, fr) in enumerate(cells):
        s.cell(i % 4, 11 + 22 * (i // 4), lab, val, fr, hot == i)
    s.text(1, 56, foot)
    return s

ANALOG = [("WAVE", "SAW", 0.0), ("DETUNE", "10ct", 0.08), ("MIX", "50%", 0.5), ("NOISE", "0%", 0.0),
          ("CUT", "2.1k", 0.71), ("RES", "24%", 0.24), ("DRIVE", "0%", 0.0), ("INT", "+7st", 0.65)]
FM6 = [("ALG", "5", 0.15), ("FEEDBK", "+3", 0.7), ("MOD", "+20%", 0.66), ("RATIO", "2", 0.56),
       ("MOD ENV", "-10%", 0.42), ("VEL MOD", "+2", 0.64), ("SPREAD", "12%", 0.12), ("SLOT", "E.PNO", 0.3)]
shots = [screen(1, "ANALOG", "OSC+FLT", ANALOG, "PADS CHORD  PRESS>CUT"),
         screen(1, "ANALOG", "OSC+FLT", ANALOG, "PADS CHORD  PRESS>CUT", hot=4),
         screen(3, "FM6", "ALGO+PATCH", FM6, "PADS CHORD  PRESS>MOD")]
K = 5
img = Image.new("RGB", (W * K + 20, (H * K + 20) * len(shots)), (40, 40, 40))
for n, s in enumerate(shots):
    for y in range(H):
        for x in range(W):
            c = (235, 240, 255) if s.p[y][x] else (0, 0, 0)
            for dy in range(K - 1):
                for dx in range(K - 1):
                    img.putpixel((10 + x * K + dx, 10 + n * (H * K + 20) + y * K + dy), c)
img.save(sys.argv[1] if len(sys.argv) > 1 else "lkscreen.png")
