"""usage: field_refs.py ASSEMBLY FIELD_SUBSTRING...  -> every ldsfld/stsfld/ldsflda of a matching field, all methods."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '~/Lean4Terria/.lake/original-item-sorting/1.4.5.8/harness/tools')
from cil_probe import Assembly, decode
asm = Assembly(sys.argv[1])
want = sys.argv[2:]
for t, m, rid, rva in asm.methods():
    if not rva:
        continue
    try:
        ins = decode(asm.body(rva))
    except Exception as e:
        continue
    for o, name, v, kind in ins:
        if kind == 'tok' and name in ('ldsfld', 'stsfld', 'ldsflda'):
            tok = asm.token(v)
            if any(w == tok for w in want):
                print('%s::%s IL_%04x %s %s' % (t, m, o, name, tok))
