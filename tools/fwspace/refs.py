"""Reference finder for the stock image. import refs; refs.into(lo, hi) lists every way into [lo, hi) (file offsets)."""
import re, struct, bisect, os
D = os.path.dirname(os.path.abspath(__file__))
st = open(D + '/stock.bin', 'rb').read()
BASE = 0x08008000
N = len(st)
# pointer words at 4-aligned and 2-aligned offsets
ptrs = []   # (target_file_off, where, thumb_bit)
for off in range(0, N - 3, 2):
    v = struct.unpack_from('<I', st, off)[0]
    if BASE <= (v & ~1) < BASE + N:
        ptrs.append(((v & ~1) - BASE, off, v & 1))
ptrs.sort()
# branch / pc-relative refs from the linear disassembly
code = []   # (target, where, kind)
rx_b = re.compile(r'^\s*([0-9a-f]+):\s+(?:[0-9a-f]{4} ?){1,2}\s+(bl|b\.w|b\.n|b[a-z]{2}\.n|b[a-z]{2}\.w|cbz|cbnz|blx)\s+(?:r\d+, )?0x([0-9a-f]+)')
rx_pc = re.compile(r'^\s*([0-9a-f]+):.*@ \((?:adr \w+, )?0x([0-9a-f]+)\)')
rx_pc2 = re.compile(r'^\s*([0-9a-f]+):.*\[pc, #\d+\]\s+@ 0x([0-9a-f]+)')
for line in open(D + '/stock.dis'):
    m = rx_b.match(line)
    if m: code.append((int(m.group(3), 16) - BASE, int(m.group(1), 16) - BASE, m.group(2))); continue
    m = rx_pc.match(line) or rx_pc2.match(line)
    if m: code.append((int(m.group(2), 16) - BASE, int(m.group(1), 16) - BASE, 'pcrel'))
code.sort()
def into(lo, hi, outside_only=True):
    out = []
    for lst, tag in ((ptrs, 'ptr'), (code, 'code')):
        i = bisect.bisect_left(lst, (lo,))
        while i < len(lst) and lst[i][0] < hi:
            t, w, k = lst[i]; i += 1
            if outside_only and lo <= w < hi: continue
            out.append((t, w, tag if tag == 'ptr' else k, k if tag == 'ptr' else ''))
    return sorted(out)
def show(lo, hi, **kw):
    r = into(lo, hi, **kw)
    print(f"refs into {lo:#x}-{hi:#x} ({hi-lo} B): {len(r)}")
    for t, w, k, x in r: print(f"   target {t:#07x}  from {w:#07x}  {k} {x}")
    return r
