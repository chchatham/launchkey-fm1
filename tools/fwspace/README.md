# fwspace — static search for free code space in the stock Launchkey image

Offline only; never talks to the device. Needs `capstone` (not in `.venv`; use a scratch venv).
The scripts read `stock.bin` and `stock.dis` from their own folder. Do not commit those two
(Novation's firmware). Regenerate them:

    python -c "import sys; sys.path.insert(0,'../../../neptune-groovebox/tools'); from mk4_syx_tool import decode_syx; \
      open('stock.bin','wb').write(decode_syx(bytearray(open('../../../neptune-groovebox/firmware/launchkeyminimk4-firmware-1563.syx','rb').read())).binary)"
    arm-none-eabi-objdump -D -b binary -marm -Mforce-thumb --adjust-vma=0x08008000 stock.bin > stock.dis

- `reach.py` — recursive-descent reachability from the vector table and every stored function
  pointer; writes `reach.pkl` (reached code bytes, literal pools, data references, call xrefs).
- `gaps.py [minlen]` — lists unreached regions with reference counts and content type.
- `fn.py` — `start(off)`, `callers(fn)`, `tree(fn, depth)`: who can reach a function.
- `refs.py` — `show(lo, hi)`: every pointer word and branch into a range (linear-sweep based).

All offsets are file offsets (VMA = offset + 0x08008000).
