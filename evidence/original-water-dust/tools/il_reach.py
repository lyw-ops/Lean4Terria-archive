"""Abstract reachability over a Cecil text IL dump with dust.type fixed.
Tracks constants only for `this/loc dust .type` loads and arithmetic on them;
every other branch condition is unknown (both successors explored).
Usage: il_reach.py FILE TYPE DUSTREF   (DUSTREF e.g. 'ldloc.3' or 'ldarg.0')"""
import re, sys
path, T, dref = sys.argv[1], int(sys.argv[2]), sys.argv[3]
lines = open(path).read().splitlines()[1:]
ins = []
for l in lines:
    m = re.match(r'(IL_[0-9a-f]+): (\S+)\s*(.*)', l)
    if m: ins.append((m.group(1), m.group(2), m.group(3)))
idx = {a: i for i, (a, _, _) in enumerate(ins)}
U = None
def c(op, arg):
    if op.startswith('ldc.i4'):
        if op in ('ldc.i4', 'ldc.i4.s'): return int(arg)
        s = op.split('.')[-1]; return -1 if s == 'm1' else int(s)
    return 'no'
state = {}; work = [(0, (), ())]
reach = set()
while work:
    i, stack, locs = work.pop()
    if i >= len(ins): continue
    if i in state:
        os_, ol = state[i]
        n = min(len(os_), len(stack))
        js = tuple(a if a == b else None for a, b in zip(os_[len(os_)-n:], stack[len(stack)-n:]))
        od = dict(ol); nd = dict(locs)
        jl = tuple(sorted((k, v) for k, v in od.items() if nd.get(k) == v))
        if (js, jl) == (os_, ol): continue
        stack, locs = js, jl
    state[i] = (stack, locs); reach.add(i)
    a, op, arg = ins[i]; st = list(stack); L = dict(locs)
    nxt = [i + 1]
    def pop(n=1):
        r = []
        for _ in range(n): r.append(st.pop() if st else U)
        return r
    k = c(op, arg)
    if k != 'no': st.append(k)
    elif op == dref or (op + ' ' + arg) == dref: st.append('DUST')
    elif op == 'ldfld' and arg.endswith('Terraria.Dust::type'):
        v = pop()[0]; st.append(T if v == 'DUST' else U)
    elif op in ('sub', 'add', 'mul', 'div', 'rem'):
        b, x = pop(2)
        if isinstance(x, int) and isinstance(b, int):
            st.append({'sub': x - b, 'add': x + b, 'mul': x * b, 'div': int(x / b) if b else U, 'rem': x % b if b else U}[op])
        else: st.append(U)
    elif op.startswith('stloc'):
        n = arg.replace('V_', '') if arg else op.split('.')[-1]
        v = pop()[0]
        if isinstance(v, int): L[n] = v
        else: L.pop(n, None)
    elif op.startswith('ldloc') and op != 'ldloca' and op != 'ldloca.s':
        n = arg.replace('V_', '') if arg else op.split('.')[-1]
        st.append(L.get(n, U))
    elif op == 'dup':
        v = pop()[0]; st += [v, v]
    elif op in ('br', 'br.s'): nxt = [idx[arg]]
    elif op in ('brtrue', 'brtrue.s', 'brfalse', 'brfalse.s'):
        v = pop()[0]; t = idx[arg]
        if isinstance(v, int):
            taken = (v != 0) == op.startswith('brtrue'); nxt = [t if taken else i + 1]
        else: nxt = [t, i + 1]
    elif re.match(r'(beq|bne\.un|blt|ble|bgt|bge)(\.un)?(\.s)?$', op):
        b, x = pop(2); t = idx[arg]
        if isinstance(x, int) and isinstance(b, int):
            base = op.split('.')[0]; un = '.un' in op
            if un and base != 'bne':
                x2, b2 = x & 0xffffffff, b & 0xffffffff
            else: x2, b2 = x, b
            r = {'beq': x2 == b2, 'bne': x2 != b2, 'blt': x2 < b2, 'ble': x2 <= b2, 'bgt': x2 > b2, 'bge': x2 >= b2}[base]
            nxt = [t if r else i + 1]
        else: nxt = [t, i + 1]
    elif op in ('ceq', 'cgt', 'clt', 'cgt.un', 'clt.un'):
        b, x = pop(2)
        if isinstance(x, int) and isinstance(b, int):
            st.append(int({'ceq': x == b, 'cgt': x > b, 'clt': x < b, 'cgt.un': (x & 0xffffffff) > (b & 0xffffffff), 'clt.un': (x & 0xffffffff) < (b & 0xffffffff)}[op]))
        else: st.append(U)
    elif op == 'switch':
        v = pop()[0]; ts = [idx[x] for x in arg.split(',')]
        if isinstance(v, int): nxt = [ts[v] if 0 <= v < len(ts) else i + 1]
        else: nxt = ts + [i + 1]
    elif op in ('ret', 'throw', 'rethrow'): nxt = []
    elif op in ('leave', 'leave.s'): nxt = [idx[arg]]
    else:
        # unknown effect: clear stack knowledge conservatively
        st = []
    st = tuple(st[-4:]); Lt = tuple(sorted(L.items()))
    for n in nxt: work.append((n, st, Lt))
rs = sorted(reach)
import json,os
if os.environ.get("DUMP"): json.dump([ins[r][0] for r in rs], open(os.environ["DUMP"],"w"))
# print ranges
start = prev = None
out = []
for r in rs:
    if start is None: start = prev = r
    elif r == prev + 1: prev = r
    else: out.append((start, prev)); start = prev = r
if start is not None: out.append((start, prev))
for s, e in out: print(f"{ins[s][0]}..{ins[e][0]}  ({e-s+1})")
print("total", len(rs), "of", len(ins))
