#!/usr/bin/env python3
"""The Launchkey's stand-alone status pictures (no host drawing its screen): one 128x64 1-bit picture per knob bank,
in the firmware's page-buffer layout (8 pages x 128 columns, a byte = 8 pixels down, bit 0 on top).
    external/venv/bin/python tools/lkstatus/gen_status.py   -> patches/status.bin (3 x 1024 B), docs/mockups/launchkey-status-*.png"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BANKS = [("ENGINE", "CC 16-23"), ("ENV+FILTER", "CC 73 72 75 79 24 74 71 25"), ("FX+MIX", "CC 91 93 26 27 7 10 28 1")]
F = ImageFont.load_default()

def text(d, x, y, s, scale=1):
    w, h = d.textbbox((0, 0), s, font=F)[2:]
    t = Image.new("1", (w, h + 2), 0); ImageDraw.Draw(t).text((0, 0), s, font=F, fill=1)
    if scale > 1: t = t.resize((t.width * scale, t.height * scale), Image.NEAREST)
    return t

def picture(tag, bank):
    im = Image.new("1", (128, 64), 0); d = ImageDraw.Draw(im)
    def put(y, s, scale=1, inv=False):
        t = text(d, 0, 0, s, scale); x = max(0, (128 - t.width) // 2)
        im.paste(t, (x, y))
    d.rectangle((0, 0, 127, 12), fill=1)
    t = text(d, 0, 0, "LAUNCHKEY FM-1  " + tag); x = (128 - t.width) // 2
    im.paste(0, (x, 1), mask=t)
    put(17, "NO FM-1 LINK")
    put(29, "plain MIDI controller")
    d.line((0, 43, 127, 43), fill=1)
    put(48, "KNOBS: " + bank)
    return im

def pages(im):
    px = im.load(); out = bytearray(1024)
    for y in range(64):
        for x in range(128):
            if px[x, y]: out[(y >> 3) * 128 + x] |= 1 << (y & 7)
    return bytes(out)

if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "HY6"
    blob = b""
    for i, (b, _) in enumerate(BANKS):
        im = picture(tag, b); blob += pages(im)
        im.resize((512, 256), Image.NEAREST).save(os.path.join(P, f"docs/mockups/launchkey-status-{i}.png"))
    open(os.path.join(P, "patches/status.bin"), "wb").write(blob)
    print("wrote patches/status.bin", len(blob))
