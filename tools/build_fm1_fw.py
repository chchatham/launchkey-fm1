#!/usr/bin/env python3
"""Build the FM1 controller firmware: stock Launchkey + patches for JIANT FM control.

Every patch is checked against the stock bytes it replaces.

Usage: build_fm1_fw.py [TAG]   TAG = 3-char USB HID marker (default FM1)
Output: firmware/fm1-fw-<TAG>.syx / .bin
"""
import os
import struct
import subprocess
import sys

# Import mk4_syx_tool from Neptune's tools
def _neptune_dir(root):
    """The Neptune Groovebox checkout (github.com/chchatham/neptune-groovebox): $NEPTUNE_DIR, or a sibling folder."""
    cands = [os.environ.get("NEPTUNE_DIR")] + [os.path.join(root, "..", n) for n in ("NeptuneSoftSynth", "neptune-groovebox")]
    for c in cands:
        if c and os.path.isdir(os.path.join(c, "tools")):
            return c
    sys.exit("Neptune Groovebox checkout not found: clone it next to this folder or set NEPTUNE_DIR")


NEPTUNE = _neptune_dir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(NEPTUNE, "tools"))
from mk4_syx_tool import decode_syx, encode_syx, FirmwareInfo, crc32

P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = (sys.argv[1] if len(sys.argv) > 1 else "FM1").encode()
assert len(TAG) == 3, f"TAG must be 3 characters, got {len(TAG)}"


def b16(src, dst):
    """Encode a Thumb-2 B (short branch) instruction."""
    off = dst - (src + 4)
    assert off % 2 == 0 and -2048 <= off < 2048, f"b16 out of range: {off}"
    return struct.pack('<H', 0xE000 | ((off >> 1) & 0x7FF))


def bw(src, dst):
    """Encode a Thumb-2 B.W (wide branch) instruction."""
    off = dst - (src + 4)
    assert off % 2 == 0 and -(1 << 24) <= off < (1 << 24), f"bw out of range: {off}"
    s = (off >> 24) & 1
    i1 = (off >> 23) & 1
    i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1
    j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH',
                       0xF000 | (s << 10) | ((off >> 12) & 0x3FF),
                       0x9000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def blw(src, dst):
    """Encode a Thumb-2 BL (branch with link) instruction."""
    off = dst - (src + 4)
    assert off % 2 == 0 and -(1 << 24) <= off < (1 << 24), f"blw out of range: {off}"
    s = (off >> 24) & 1
    i1 = (off >> 23) & 1
    i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1
    j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH',
                       0xF000 | (s << 10) | ((off >> 12) & 0x3FF),
                       0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def blob(name, off, maxlen, desc, base_dir=None):
    """Read a binary blob and return a patch tuple."""
    if base_dir is None:
        base_dir = os.path.join(P, "patches")
    path = os.path.join(base_dir, name)
    with open(path, "rb") as f:
        data = f.read()
    assert len(data) <= maxlen, f"{name} is {len(data)} bytes, max {maxlen}"
    return (off, None, data, desc)


# Get symbols from the linked ELF
SYM = {}
elf_path = os.path.join(P, "patches/fm1_init.elf")
if os.path.exists(elf_path):
    for line in subprocess.run(
        ["arm-none-eabi-nm", elf_path],
        capture_output=True, text=True, check=True
    ).stdout.splitlines():
        parts = line.split()
        if len(parts) == 3:
            SYM[parts[2]] = int(parts[0], 16) - 0x08008000


# ============================================================
# PATCH LIST
# (file_offset, expected_stock_bytes_or_None, new_bytes, description)
# ============================================================
PATCHES = [
    # --- Build marker ---
    (0x0B16A, b"HID", TAG, "USB HID interface string = build tag (host-readable marker)"),

    # --- On-screen markers (cosmetic) ---
    (0x26C6A, b"Settings", b"FM1 CTRL", "on-screen marker: Settings -> FM1 CTRL"),

    # --- Hands-free firmware update (from Neptune) ---
    (0x0C692, bytes.fromhex("a8b9"), b16(0xC692, 0xC6C0),
     "auto-confirm update: cbnz r0 -> b 0xC6C0"),

    # --- Disable Settings menu (from Neptune) ---
    (0x1C366, bytes.fromhex("01f029fa"), b"\x00\xbf\x00\xbf",
     "no Settings menu: bl claim(0x1A, 0x10) -> nop nop"),

    # --- Disable firmware Arp toggle (from Neptune, frees the button for banking) ---
    (0x1B7FE, bytes.fromhex("01f0ddff"), b"\x00\xbf\x00\xbf",
     "no firmware Arp toggle: bl claim(0x1E, 0x01) -> nop nop"),

    # --- Disable firmware Scale toggle (from Neptune, frees the button) ---
    (0x195C8, bytes.fromhex("04f0f8f8"), b"\x00\xbf\x00\xbf",
     "no firmware Scale toggle: bl claim(0x42, 0x0F) -> nop nop"),

    # --- Display lock: only host bitmap (layer 0) or blank (from Neptune) ---
    (0x0A748, bytes.fromhex("06f041f8"), b16(0xA748, 0xA77A) + b"\x00\xbf",
     "display lock: bl get_f3 -> b 0xA77A; nop"),

    # --- Layer 1 never accepted: no firmware pop-ups (from Neptune) ---
    (0x1053A, bytes.fromhex("60b9"), b16(0x1053A, 0x10556),
     "no pop-up redraws: cbnz r0 -> b 0x10556"),

    # --- Shift never claims pads (from Neptune) ---
    (0x1AC6E, bytes.fromhex("b8b1"), b16(0x1AC6E, 0x1ACA0),
     "no Shift layer: cbz r0 -> b 0x1ACA0"),

    # --- Shift + encoder still sends CCs (from Neptune NPF) ---
    (0x18F14, bytes.fromhex("58b1"), b16(0x18F14, 0x18F2E),
     "Shift + encoder sends: cbz r0 -> b 0x18F2E"),

    # --- FM1 code, in the dead "43 01" reboot-prompt code (same space the Neptune build reuses) ---
    blob("press.bin", 0x29020, 50,
         "43 01 handler disabled; fm1_press: init on first press, bank switching, remap"),
    blob("init.bin", 0x1A794, 116,
         "fm1_init (feature defaults) + fm1_bank (in dead 43 01 prompt UI)"),
    blob("init2.bin", 0x1A80C, 86,
         "remap_encoders + bank CC table (in stubbed 43 01 prompt callbacks)"),
    # The prompt's callbacks are registered at boot (0x1A896) and called by the stock module
    # dispatch (0xE432, 0xE7B0), so each must stay a valid function: stub them exactly as Neptune does.
    (0x1A808, bytes.fromhex("10b5"), b"\x70\x47", "43 01 prompt refresh callback -> bx lr"),
    (0x1A862, bytes.fromhex("80b5"), b"\x70\x47", "43 01 prompt release callback -> bx lr"),
    (0x1A8CC, bytes.fromhex("38b5"), b"\x70\x47", "43 01 prompt press handler -> bx lr"),
    (0x1A974, bytes.fromhex("0a4a"), b"\x70\x47", "43 01 prompt timer -> bx lr"),
]

# Debug SysEx handler (from Neptune): F0 00 20 29 00 7D <addr:5><a0:5><a1:5> F7
# Allows peek/poke/call from the Mac via nepdbg.py. Essential for verification.
NEPTUNE_PATCHES = os.path.join(NEPTUNE, "neptune-patches")

PATCHES += [
    blob("handler.bin", 0x29052, 44,
         "debug SysEx handler (peek/poke/call from Mac via nepdbg.py)",
         base_dir=NEPTUNE_PATCHES),
    blob("cave.bin", 0x29866, 94,
         "debug SysEx body (in dead erase routine)",
         base_dir=NEPTUNE_PATCHES),
]

# Wire the press/release listener stubs to our handler.
# File 0x1A6DC: press stub (stock: b.w 0x1E858, a getter → effectively no-op)
# File 0x1A6E0: release stub (stock: same)
# Press fires for EVERY control press with r0 = control id.
for name, lo, hi in (("fm1_press", 0x29024, 0x29052), ("fm1_init", 0x1A794, 0x1A808),
                     ("fm1_bank", 0x1A794, 0x1A808), ("remap_encoders", 0x1A80C, 0x1A862),
                     ("bank_ccs", 0x1A80C, 0x1A862)):
    assert name in SYM, f"{name} missing from fm1_init.elf: run patches/build.sh first"
    assert lo <= SYM[name] < hi, f"{name} at file {SYM[name]:#x}, outside its cave {lo:#x}-{hi:#x}"
PATCHES += [
    (0x1A6DC, None, bw(0x1A6DC, SYM["fm1_press"]),
     "press-list stub -> fm1_press (boot init + bank switching)"),
    (0x1A6E0, None, b"\x70\x47",  # bx lr
     "release-list stub -> bx lr"),
]


# ============================================================
# BUILD
# ============================================================

stock_path = os.path.join(NEPTUNE, "firmware/launchkeyminimk4-firmware-1563.syx")
if not os.path.exists(stock_path):
    print(f"ERROR: Stock firmware not found at {stock_path}")
    sys.exit(1)

with open(stock_path, "rb") as f:
    stock = decode_syx(bytearray(f.read()))
fw = bytearray(stock.binary)

for off, old, new, desc in PATCHES:
    if old is None:
        old = bytes(fw[off:off + len(new)])
    assert len(old) == len(new), f"{desc}: size mismatch (old={len(old)}, new={len(new)})"
    actual = bytes(fw[off:off + len(old)])
    assert actual == old, (
        f"{desc}: stock has {actual.hex()} at {off:#x}, expected {old.hex()}")
    fw[off:off + len(new)] = new
    print(f"  {off:#07x} ({len(new):3d}B): {desc}")

info = FirmwareInfo(
    manufacturer=stock.manufacturer,
    model=stock.model,
    build=stock.build,
    payload_size=len(fw),
    crc=crc32(bytearray(fw)),
    binary=bytes(fw),
)

stem = os.path.join(P, f"firmware/fm1-fw-{TAG.decode()}")
syx_data = encode_syx(info)
with open(stem + ".syx", "wb") as f:
    f.write(syx_data)
with open(stem + ".bin", "wb") as f:
    f.write(fw)
assert decode_syx(bytearray(syx_data)).binary == bytes(fw)

diff_count = sum(a != b for a, b in zip(fw, stock.binary))
print(f"\nwrote {stem}.syx  ({diff_count} bytes differ from stock, crc32={info.crc:#010x})")
