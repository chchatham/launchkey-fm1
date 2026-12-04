#!/usr/bin/env python3
"""Build the hybrid firmware: Neptune build NPF + FM-1 controller functions (patches/hybrid.S).

The base is the NPF image itself, not stock, so every byte NPF patches stays exactly as NPF has
it. Each change is checked against the NPF bytes it replaces, and the result is compared with
NPF: only the changes listed here may differ, and none may fall in a no-touch region.

Usage: build_hybrid_fw.py [TAG]   TAG = 3-char USB tag (default HY6)
Output: firmware/hybrid-fw-<TAG>.syx / .bin    (run patches/build.sh first)
"""
import os
import struct
import subprocess
import sys

P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _neptune_dir(root):
    """The Neptune Groovebox checkout (github.com/chchatham/neptune-groovebox): $NEPTUNE_DIR, or a sibling folder."""
    cands = [os.environ.get("NEPTUNE_DIR")] + [os.path.join(root, "..", n) for n in ("NeptuneSoftSynth", "neptune-groovebox")]
    for c in cands:
        if c and os.path.isdir(os.path.join(c, "tools")):
            return c
    sys.exit("Neptune Groovebox checkout not found: clone it next to this folder or set NEPTUNE_DIR")


NEPTUNE = _neptune_dir(P)
sys.path.insert(0, os.path.join(NEPTUNE, "tools"))
from mk4_syx_tool import decode_syx, encode_syx, FirmwareInfo, crc32  # noqa: E402

BASE = 0x08008000
TAG = (sys.argv[1] if len(sys.argv) > 1 else "HY6").encode()
assert len(TAG) == 3, "TAG must be 3 characters"

# Never changed, in any circumstances (file offsets): vector table / start of image, USB
# descriptors and strings except the 3-byte tag, update code, SysEx handler chain, reset code.
NO_TOUCH = [(0x0000, 0x0400), (0xB068, 0xB16A), (0xB16D, 0xB190), (0xC5F4, 0xC730),
            (0x13890, 0x13AE2), (0x28300, 0x29900), (0x2B480, 0x2B4DE)]
# Code space: the Chord Map index table is file 0x200-0x6600; 0x200-0x203 is read by the version
# report and the font starts at 0x6600, so keep clear of both ends.
SPACE = (0x0400, 0x6000)
CHORD_TABLE = (0x0200, 0x6600)


def bw(src, dst):
    """Thumb-2 B.W from file offset src to file offset dst."""
    off = dst - (src + 4)
    assert off % 2 == 0 and -(1 << 24) <= off < (1 << 24)
    s = (off >> 24) & 1
    i1 = (off >> 23) & 1
    i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1
    j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF),
                       0x9000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def symbols(elf):
    out = subprocess.run(["arm-none-eabi-nm", elf], capture_output=True, text=True, check=True).stdout
    return {p[2]: int(p[0], 16) - BASE for p in (l.split() for l in out.splitlines()) if len(p) == 3}


def build():
    with open(os.path.join(NEPTUNE, "firmware/neptune-fw-NPF.syx"), "rb") as f:
        npf = decode_syx(bytearray(f.read()))
    base = bytes(npf.binary)
    assert base[0xB16A:0xB16D] == b"NPF", "base image is not NPF"

    sym = symbols(os.path.join(P, "patches/hybrid.elf"))
    nep = symbols(os.path.join(NEPTUNE, "neptune-patches/ccbtn.elf"))
    with open(os.path.join(P, "patches/hyb.bin"), "rb") as f:
        hyb = f.read()
    assert sym["hyb_press"] == SPACE[0] and SPACE[0] + len(hyb) <= SPACE[1], "hybrid code outside its space"
    assert sym["BTN_PRESS"] == nep["btn_press"], "hybrid.elf was linked against a different btn_press"
    # NPF's press stub must be the branch to btn_press that hyb_press now ends with
    npf_stub = bw(0x1A6DC, nep["btn_press"])

    # The three Chord Map pad callbacks stay registered and are called for EVERY control press /
    # pressure / release, in every mode. Press and pressure must return 0 ("not mine"): build HY1
    # used a bare `bx lr`, which returned the control id, so every press except id 0 was swallowed
    # (pads 2-16, Play, Record, keys sent nothing). Release keeps its stock code (it does general
    # work: 0x1C614() and 0x1066A(id)); only its call into the chord player (0x1E416, which can
    # reach the table reader 0x1E05E) is removed.
    ret0 = bytes.fromhex("00207047")            # movs r0, #0 ; bx lr
    nop_w = bytes.fromhex("aff30080")           # nop.w
    # HY3: Neptune's pressure rainbow (pad_value, file 0x1A80C, seven colours) replaced in place by a continuous
    # one (patches/rainbow.S), linked against the same stock functions and Neptune's daw_pad. Its slot ends at
    # 0x1A861: the stub at 0x1A862 stays.
    with open(os.path.join(P, "patches/rainbow.bin"), "rb") as f:
        rainbow = f.read()
    rsym = symbols(os.path.join(P, "patches/rainbow.elf"))
    assert rsym["pad_value"] == nep["pad_value"] == 0x1A80C and len(rainbow) <= 86, "rainbow outside its slot"
    assert rsym["daw_pad"] == nep["daw_pad"], "rainbow.elf was linked against a different daw_pad"
    assert base[0x1A862:0x1A864] == bytes.fromhex("7047"), "the stub after the rainbow's slot is not bx lr"
    patches = [  # (file offset, NPF bytes, new bytes, description)
        (0x0B16A, b"NPF", TAG, "USB tag"),
        (sym["hyb_press"], base[SPACE[0]:SPACE[0] + len(hyb)], hyb,
         "hybrid code in the Chord Map index table"),
        (0x1CA34, bytes.fromhex("7fb50b28"), ret0, "Chord Map pad press callback -> return 0"),
        (0x1CA9C, bytes.fromhex("0b2817d8"), ret0, "Chord Map pad pressure callback -> return 0"),
        (0x1CB12, bytes.fromhex("01f080fc"), nop_w, "Chord Map pad release callback: drop bl 0x1E416"),
        (0x1A6DC, npf_stub, bw(0x1A6DC, sym["hyb_press"]),
         "press-list stub -> hyb_press (which continues into Neptune's btn_press)"),
        (0x1A80C, base[0x1A80C:0x1A80C + len(rainbow)], rainbow,
         "pad pressure rainbow: continuous (pad_value, in Neptune's own slot)"),
    ]
    fw = bytearray(base)
    allowed = set()
    for off, old, new, desc in patches:
        assert len(old) == len(new), desc
        assert bytes(fw[off:off + len(old)]) == old, (
            f"{desc}: NPF has {bytes(fw[off:off + len(old)]).hex()} at {off:#x}, expected {old.hex()}")
        for lo, hi in NO_TOUCH:
            assert off + len(new) <= lo or off >= hi, f"{desc}: {off:#x} is in no-touch {lo:#x}-{hi:#x}"
        fw[off:off + len(new)] = new
        allowed.update(range(off, off + len(new)))
        print(f"  {off:#07x} ({len(new):3d}B): {desc}")

    diff = [i for i in range(len(fw)) if fw[i] != base[i]]
    assert set(diff) <= allowed, "bytes changed outside the patch list"
    for lo, hi in NO_TOUCH:
        assert fw[lo:hi] == base[lo:hi], f"no-touch region {lo:#x}-{hi:#x} differs from NPF"
    # the chord table is only replaced where the hybrid code sits
    assert all(SPACE[0] <= i < SPACE[1] for i in diff if CHORD_TABLE[0] <= i < CHORD_TABLE[1])

    info = FirmwareInfo(manufacturer=npf.manufacturer, model=npf.model, build=npf.build,
                        payload_size=len(fw), crc=crc32(bytearray(fw)), binary=bytes(fw))
    stem = os.path.join(P, f"firmware/hybrid-fw-{TAG.decode()}")
    syx = encode_syx(info)
    assert decode_syx(bytearray(syx)).binary == bytes(fw)
    with open(stem + ".syx", "wb") as f:
        f.write(syx)
    with open(stem + ".bin", "wb") as f:
        f.write(fw)
    print(f"\nwrote {stem}.syx  ({len(diff)} bytes differ from NPF, crc32={info.crc:#010x})")
    return bytes(fw)


if __name__ == "__main__":
    build()
