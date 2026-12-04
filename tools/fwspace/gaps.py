import pickle, os, struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
D = os.path.dirname(os.path.abspath(__file__))
R = pickle.load(open(D + '/reach.pkl', 'rb')); st = open(D + '/stock.bin', 'rb').read(); N = len(st); BASE = 0x08008000
code, lit, dref = R['code'], R['lit'], R['dref']
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
# even pointer words anywhere (2-aligned) = possible data refs
ptr = {}
for off in range(0, N - 3, 2):
    v = struct.unpack_from('<I', st, off)[0]
    if BASE <= v < BASE + N: ptr.setdefault((v & ~1) - BASE, []).append(off)
def gaps(minlen=16):
    i = 0
    while i < N:
        if not code[i] and not lit[i]:
            j = i
            while j < N and not code[j] and not lit[j]: j += 1
            if j - i >= minlen: yield i, j
            i = j
        else: i += 1
def looks_code(a, b):
    n = ok = 0; off = a
    while off < b - 1:
        ins = next(md.disasm(st[off:off + 4], BASE + off, 1), None)
        if ins is None: off += 2; n += 1; continue
        ok += 1; n += 1; off += ins.size
    return ok / max(n, 1)
if __name__ == '__main__':
    tot = 0
    for a, b in gaps(int(sys.argv[1]) if len(sys.argv) > 1 else 24):
        dr = sorted(t for t in dref if a <= t < b); pr = sorted(t for t in ptr if a <= t < b and not (a <= ptr[t][0] < b))
        blob = st[a:b]; z = blob.count(0) / len(blob); asc = sum(32 <= c < 127 for c in blob) / len(blob)
        first = st[a:a + 2].hex()
        tot += b - a
        print(f"{a:#07x}-{b:#07x} {b-a:6d}B  drefs {len(dr):3d} ptrs {len(pr):3d}  zero {z:4.0%} ascii {asc:4.0%} dec {looks_code(a,b):4.0%}  {blob[:12].hex()}")
    print("total", tot)
