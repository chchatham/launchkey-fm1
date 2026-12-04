"""fn.start(off) -> function start containing off (nearest preceding xref'd 'bl' target or root); fn.callers(start)."""
import pickle, os, bisect
D = os.path.dirname(os.path.abspath(__file__))
R = pickle.load(open(D + '/reach.pkl', 'rb'))
xref, roots, code = R['xref'], R['roots'], R['code']
starts = sorted(set(t for t, l in xref.items() if any(k == 'bl' for _, k in l)) | set(r for r in roots if code[r]))
def start(off):
    i = bisect.bisect_right(starts, off) - 1
    return starts[i]
def end(s):
    i = bisect.bisect_right(starts, s)
    return starts[i] if i < len(starts) else len(code)
def callers(s):
    out = []
    for frm, k in xref.get(s, []): out.append((start(frm), frm, k))
    for w in roots.get(s, []): out.append((None, w, 'ptr@'))
    return out
def tree(s, depth=3, ind=0, seen=None):
    seen = seen if seen is not None else set()
    for fs, frm, k in callers(s):
        print('  ' * ind + (f"<- fn {fs:#07x} (at {frm:#07x}, {k})" if fs is not None else f"<- pointer stored at {frm:#07x}"))
        if fs is not None and fs not in seen and depth > 1:
            seen.add(fs); tree(fs, depth - 1, ind + 1, seen)
