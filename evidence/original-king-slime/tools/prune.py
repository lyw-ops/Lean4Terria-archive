"""Constant-folding reachability over one method's CIL.

usage: reach.py ASSEMBLY TYPE METHOD 'arg2.type=39' 'loc0=1' ...
Known facts: `argN.field=value` (an ldfld of that field on that argument yields the constant) and `locN=value`
(initial value of a local; later stores of constants are tracked, other stores make it unknown).
Explores every path; a conditional branch whose operands are constants takes only the decided edge.
Prints the reachable call sites matching --calls (substring) and every undecided branch on reachable code.
"""
import struct, sys, re
sys.path.insert(0, __import__('os').path.dirname(__file__))
from cil_probe import Assembly, OPER1, OPER2, N1, find_method

asm = Assembly(sys.argv[1]); tname, mname = sys.argv[2], sys.argv[3]
facts = sys.argv[4:]
calls = [f.split('=', 1)[1] for f in facts if f.startswith('--calls=')]
SF={f[2:].split('=')[0]:int(f.split('=')[1]) for f in facts if f.startswith('S:')}
CF={f[2:].split('=')[0]:int(f.split('=')[1]) for f in facts if f.startswith('C:')}
RANGE=[int(x,16) for f in facts if f.startswith('--range=') for x in f[8:].split('-')]
facts=[f for f in facts if not f.startswith(('S:','C:'))]
facts = [f for f in facts if not f.startswith('--')]
argf, locs0, locf = {}, {}, {}
for f in facts:
    k, v = f.split('=')
    if k.startswith('arg'):
        a, fld = k[3:].split('.', 1); argf[(int(a), fld)] = int(v)
    elif k.startswith('loc') and '.' in k:
        a, fld = k[3:].split('.', 1); locf[(int(a), fld)] = int(v)
    else:
        locs0[int(k[3:])] = int(v)

def decode(code):
    out, p = [], 0
    while p < len(code):
        o = p; op = code[p]; p += 1
        if op == 0xFE:
            op2 = code[p]; p += 1
            if op2 in OPER2:
                name, sz, kind = OPER2[op2]
            else:
                out.append((o, N1.get(0xFE00 | op2, 'fe%02x' % op2), None, None, p)); continue
        elif 0x15 <= op <= 0x1E:
            out.append((o, 'ldc.i4', op - 0x16, 'i', p)); continue
        elif op == 0x45:
            cnt = struct.unpack_from('<I', code, p)[0]; p += 4
            rel = [struct.unpack_from('<i', code, p + 4 * i)[0] for i in range(cnt)]; p += 4 * cnt
            out.append((o, 'switch', [p + r for r in rel], 'sw', p)); continue
        elif op in OPER1:
            name, sz, kind = OPER1[op]
        else:
            out.append((o, N1.get(op, 'op%02x' % op), None, None, p)); continue
        raw = code[p:p + sz]; p += sz
        if kind == 'r': v = struct.unpack('<f' if sz == 4 else '<d', raw)[0]
        elif kind == 'tok': v = struct.unpack('<I', raw)[0]
        else:
            v = int.from_bytes(raw, 'little', signed=True)
            if kind == 'br': v = p + v
        out.append((o, name, v, kind, p))
    return out

(_, _, _, rva), = [h for h in find_method(asm, tname, mname)][:1]
ins = decode(asm.body(rva)); at = {i[0]: n for n, i in enumerate(ins)}
U = None
KEEP = {int(f[len('--keep='):]) for f in sys.argv[4:] if f.startswith('--keep=')}
TRACK = set(locs0) | {int(f[len('--track='):]) for f in sys.argv[4:] if f.startswith('--track=')}
reached_calls, undecided = {}, {}
seen = set(); REACHED=set()
START=0
work = [(RANGE[0] if RANGE else 0, (), tuple(sorted(locs0.items())))]
CMP = {'beq': lambda a, b: a == b, 'bne.un': lambda a, b: a != b, 'bgt': lambda a, b: a > b, 'bge': lambda a, b: a >= b,
       'blt': lambda a, b: a < b, 'ble': lambda a, b: a <= b, 'bgt.un': lambda a, b: a > b, 'bge.un': lambda a, b: a >= b,
       'blt.un': lambda a, b: a < b, 'ble.un': lambda a, b: a <= b}
while work:
    pc, stack, locs = work.pop()
    key = (pc, locs)
    if key in seen: continue
    seen.add(key)
    stack = list(stack); locs = dict(locs)
    n = at[pc]
    while True:
        o, name, v, kind, nxt = ins[n]
        REACHED.add(o)
        tok = asm.token(v) if kind == 'tok' else ''
        def pop():
            return stack.pop() if stack else U
        base = name.rstrip('.s') if name.endswith('.s') else name
        if name == 'ldc.i4' or name == 'ldc.i8': stack.append(v)
        elif name in ('ldc.r4', 'ldc.r8'): stack.append(('f', v))
        elif name.startswith('ldarg'):
            idx = v if v is not None else int(name.split('.')[1]); stack.append(('arg', idx))
        elif name == 'ldsfld':
            fld = tok.split('::')[-1]; stack.append(SF.get(fld, U))
        elif name == 'ldfld' or name == 'ldflda':
            a = pop(); fld = tok.split('::')[-1]
            stack.append(argf.get((a[1], fld)) if isinstance(a, tuple) and a[0] == 'arg'
                         else locf.get((a[1], fld)) if isinstance(a, tuple) and a[0] == 'loc' else U)
        elif name.startswith('ldloca'):
            if v not in KEEP: locs.pop(v, None)
            stack.append(U)
        elif name.startswith('ldloc') and not name.startswith('ldloca'):
            idx = v if v is not None else int(name.split('.')[1])
            stack.append(locs.get(idx, ('loc', idx) if any(k[0] == idx for k in locf) else U))
        elif name.startswith('stloc'):
            idx = v if v is not None else int(name.split('.')[1]); x = pop()
            if isinstance(x, int) and idx in TRACK: locs[idx] = x
            else: locs.pop(idx, None)
        elif name in ('ceq', 'cgt', 'clt', 'cgt.un', 'clt.un'):
            b, a = pop(), pop()
            if isinstance(a, int) and isinstance(b, int):
                stack.append(int({'ceq': a == b, 'cgt': a > b, 'clt': a < b, 'cgt.un': a > b, 'clt.un': a < b}[name]))
            else: stack.append(U)
        elif name in ('add', 'sub', 'mul'):
            b, a = pop(), pop()
            stack.append({'add': lambda: a + b, 'sub': lambda: a - b, 'mul': lambda: a * b}[name]() if isinstance(a, int) and isinstance(b, int) else U)
        elif name == 'dup': x = pop(); stack += [x, x]
        elif name == 'pop': pop()
        elif name in ('call', 'callvirt', 'newobj'):
            sig = re.search(r'\((.*)\)', tok); argc = 0 if not sig or not sig.group(1) else sig.group(1).count(',') + 1
            for _ in range(argc + (1 if name == 'callvirt' else 0)): pop()
            if any(c in tok for c in calls): reached_calls.setdefault(o, tok)
            mn=tok.split('::')[-1].split('(')[0]
            if not (tok.endswith(' void') or 'System.Void' in tok): stack.append(CF.get(mn, U))
            else: stack.append(CF.get(mn, U))
        elif name == 'ret': break
        elif name in ('br', 'br.s', 'leave', 'leave.s'):
            n = at[v]; continue
        elif name == 'switch':
            x = pop()
            targets = v + [nxt]
            if isinstance(x, int):
                t = v[x] if 0 <= x < len(v) else nxt
                n = at[t]; continue
            undecided.setdefault(o, 'switch')
            for t in targets: work.append((t, tuple(stack), tuple(sorted(locs.items()))))
            break
        elif kind == 'br':
            b0 = base
            if b0 in ('brtrue', 'brfalse', 'brinst', 'brnull', 'brzero'):
                x = pop()
                if isinstance(x, int):
                    take = (x != 0) == (b0 in ('brtrue', 'brinst'))
                    n = at[v] if take else at[nxt]; continue
                undecided.setdefault(o, name + ' ' + str(x))
            else:
                b, a = pop(), pop()
                if isinstance(a, int) and isinstance(b, int):
                    n = at[v] if CMP[b0](a, b) else at[nxt]; continue
                undecided.setdefault(o, f'{name} {a} {b}')
            work.append((v, tuple(stack), tuple(sorted(locs.items()))))
            n = at[nxt]; continue
        else:
            # generic: unknown effect; most loads push one value
            if name.startswith(('ld', 'conv', 'box', 'isinst', 'castclass', 'neg', 'not', 'op')):
                if name.startswith(('conv', 'neg', 'not', 'box', 'isinst', 'castclass')): pop()
                stack.append(U)
            elif name.startswith(('st',)):
                pop(); pop()
        n += 1
for o, t in sorted(reached_calls.items()): print('CALL IL_%04x %s' % (o, t))
print('undecided branches:', len(undecided))
for o, t in sorted(undecided.items()): print('  IL_%04x %s' % (o, t))

import json
json.dump(sorted(REACHED), open('/dev/stdout' if not [f for f in sys.argv if f.startswith('--out=')] else [f for f in sys.argv if f.startswith('--out=')][0][6:],'w'))
