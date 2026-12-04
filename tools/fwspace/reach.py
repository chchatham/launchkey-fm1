"""Recursive-descent reachability over the stock Launchkey image (file offsets).
Roots: vector table + every 4-aligned word that is an odd address inside the image (over-approximation).
Usage: reach.py [image.bin [out.pkl]].  Writes reach.pkl: code (set of reached code bytes), lit (literal-pool bytes), dref (data addresses referenced), calls."""
import struct, pickle, os, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
from capstone.arm import *
D = os.path.dirname(os.path.abspath(__file__))
IMG = sys.argv[1] if len(sys.argv) > 1 else D + '/stock.bin'      # image to analyse
OUT = sys.argv[2] if len(sys.argv) > 2 else D + '/reach.pkl'
st = open(IMG, 'rb').read(); N = len(st); BASE = 0x08008000
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS); md.detail = True
code = bytearray(N); lit = bytearray(N); dref = {}; xref = {}; roots = {}
def inimg(v): return BASE <= v < BASE + N
for off in range(0, N - 3, 4):
    v = struct.unpack_from('<I', st, off)[0]
    if v & 1 and inimg(v & ~1): roots.setdefault((v & ~1) - BASE, []).append(off)
work = list(roots); problems = []
def add(t, frm, kind):
    xref.setdefault(t, []).append((frm, kind))
    if 0 <= t < N and not code[t]: work.append(t)
def decode(off):
    for i in md.disasm(st[off:off + 4], BASE + off, 1): return i
    return None
while work:
    off = work.pop()
    recent = []
    while 0 <= off < N - 1 and not code[off]:
        i = decode(off)
        if i is None: problems.append(('undecodable', off)); break
        for k in range(i.size): code[off + k] = 1
        m = i.mnemonic; ops = i.operands; nxt = off + i.size
        # pc-relative literal / adr
        for o in ops:
            if o.type == ARM_OP_MEM and o.mem.base == ARM_REG_PC and o.mem.index == 0:
                t = ((i.address + 4) & ~3) + o.mem.disp - BASE
                if 0 <= t < N - 3:
                    sz = 8 if m.startswith(('ldrd', 'vldr')) else 4
                    for k in range(sz): lit[t + k] = 1
                    v = struct.unpack_from('<I', st, t)[0]
                    if inimg(v & ~1): dref.setdefault((v & ~1) - BASE, []).append((off, 'lit', v & 1))
        if m.startswith('adr') or (m.startswith('add') and len(ops) >= 2 and ops[1].type == ARM_OP_REG and ops[1].reg == ARM_REG_PC and ops[-1].type == ARM_OP_IMM and len(ops) == 3):
            t = ((i.address + 4) & ~3) + ops[-1].imm - BASE
            dref.setdefault(t, []).append((off, 'adr', 0))
        g = set(i.groups)
        stop = False
        if m.startswith(('tbb', 'tbh')):
            # bounded by a preceding cmp rX,#n ; table follows the instruction
            n = None
            for p in reversed(recent[-6:]):
                if p.mnemonic.startswith('cmp') and p.operands[1].type == ARM_OP_IMM: n = p.operands[1].imm; break
            w = 1 if m.startswith('tbb') else 2
            if n is None: problems.append(('tb-unbounded', off)); break
            # count: entries 0..n (bhi/bcs guard) - take n+1, clipped when a target would go backwards past table
            cnt = n + 1
            for k in range(cnt):
                e = st[nxt + k] if w == 1 else struct.unpack_from('<H', st, nxt + 2 * k)[0]
                for b in range(w): lit[nxt + k * w + b] = 1
                add(nxt + 2 * e, off, 'tb')
            break
        if m in ('bl', 'blx') and ops and ops[0].type == ARM_OP_IMM:
            add(ops[0].imm - BASE, off, 'bl')
        elif m.startswith(('cbz', 'cbnz')):
            add(ops[1].imm - BASE, off, 'cb')
        elif m.startswith('b') and ops and ops[0].type == ARM_OP_IMM and not m.startswith(('bic', 'bfi', 'bfc', 'bkpt')):
            add(ops[0].imm - BASE, off, 'b')
            if i.cc in (ARM_CC_AL, ARM_CC_INVALID): stop = True
        elif m.startswith('bx') or (m.startswith('pop') and any(o.reg == ARM_REG_PC for o in ops)) \
             or (m.startswith(('ldm', 'ldr', 'mov', 'add')) and ops and ops[0].type == ARM_OP_REG and ops[0].reg == ARM_REG_PC) \
             or (m.startswith('ldm') and any(o.type == ARM_OP_REG and o.reg == ARM_REG_PC for o in ops)):
            if i.cc in (ARM_CC_AL, ARM_CC_INVALID): stop = True
            if m.startswith(('mov', 'add', 'ldr')) : problems.append(('computed-pc', off, m, i.op_str))
        elif m in ('udf', 'bkpt'): stop = True
        recent.append(i)
        if stop: break
        off = nxt
pickle.dump(dict(code=bytes(code), lit=bytes(lit), dref=dref, xref=xref, roots=roots, problems=problems), open(OUT, 'wb'))
print("code bytes", sum(code), "literal bytes", sum(lit), "of", N, "| roots", len(roots), "| problems", len(problems))
from collections import Counter
print(Counter(p[0] for p in problems))
for p in problems[:25]: print("  ", p[0], hex(p[1]), *p[2:])
