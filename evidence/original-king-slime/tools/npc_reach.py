"""Constant-propagation reachability over SpawnAnNPC with declared statics / Spawner fields.
Unknown values explore both branch directions. Prints the reachable instructions in a range.
Usage: night_reach.py FILE START END [KEY=VAL ...]   (KEY like Main::dayTime, F::type for this.type, or ARGn for ldarg.n)"""
import re, sys
path, a, b = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16)
known = {}
THIS = True  # ldarg.0 is `this`; F::field keys give its instance fields
for kv in sys.argv[4:]:
    k, v = kv.split('='); known[k] = int(v)
ins = []
for l in open(path).read().splitlines()[1:]:
    m = re.match(r'(IL_[0-9a-f]+): (\S+)\s*(.*)', l)
    if m: ins.append(m.groups())
idx = {x[0]: i for i, x in enumerate(ins)}
def name(arg):
    m = re.search(r'Terraria\.(?:NPC/Spawner|Main|NPC|WorldGen/Skyblock|GameContent\.Events\.\w+|WorldGen)::(\w+)', arg)
    if not m: return None
    t = 'S' if 'NPC/Spawner' in arg else re.search(r'Terraria\.([\w./]+)::', arg).group(1)
    return f"{t.split('.')[-1].split('/')[-1] if t!='S' else 'S'}::{m.group(1)}"
state = {}; work = [(0, (), ())]; reach = set()
U = None
while work:
    i, st, lc = work.pop()
    if i >= len(ins): continue
    if i in state:
        os_, ol = state[i]; n = min(len(os_), len(st))
        js = tuple(x if x == y else None for x, y in zip(os_[len(os_)-n:], st[len(st)-n:]))
        jl = tuple(sorted(set(ol) & set(lc)))
        if (js, jl) == (os_, ol): continue
        st, lc = js, jl
    state[i] = (st, lc); reach.add(i)
    a_, op, arg = ins[i]; s = list(st); L = dict(lc); nxt = [i + 1]
    def pop(k=1):
        return [s.pop() if s else U for _ in range(k)]
    if op.startswith('ldc.i4'):
        v = int(arg) if op in ('ldc.i4', 'ldc.i4.s') else (-1 if op.endswith('m1') else int(op.split('.')[-1])); s.append(v)
    elif op.startswith('ldarg') and not op.startswith('ldarga'):
        n = arg.replace('V_', '') if arg else op.split('.')[-1]
        s.append('THIS' if n == '0' and THIS else known.get('ARG' + n))
    elif op == 'ldsfld':
        nm = name(arg); s.append(known.get(nm) if nm else U)
    elif op == 'ldfld':
        obj = pop()[0]; nm = name(arg)
        if THIS:
            fm = re.search(r'::(\w+)$', arg)
            s.append(known.get('F::' + fm.group(1)) if obj == 'THIS' and fm and ('Terraria.NPC::' in arg or 'Terraria.Entity::' in arg) else U)
        else:
            s.append(known.get(nm) if nm and nm.startswith('S::') else U)
    elif op in ('call', 'callvirt'):
        m = re.search(r'\((.*)\)$', arg); nargs = 0 if not m or not m.group(1) else m.group(1).count(',') + 1
        instance = op == 'callvirt' or 'NPC/Spawner::' in arg.split('(')[0]
        pop(nargs + (1 if instance else 0))
        nm = re.search(r'::(\w+)\(', arg); key = ('call::' + nm.group(1)) if nm else None
        if not arg.startswith('System.Void'): s.append(known.get(key) if key else U)
    elif op.startswith('stloc'):
        n = arg.replace('V_', '') if arg else op.split('.')[-1]; v = pop()[0]
        L = {k: x for k, x in L.items() if k != n}
        if isinstance(v, int): L[n] = v
    elif op.startswith('ldloc') and not op.startswith('ldloca'):
        n = arg.replace('V_', '') if arg else op.split('.')[-1]; s.append(L.get(n, U))
    elif op in ('br', 'br.s'): nxt = [idx[arg]]
    elif op in ('brtrue', 'brtrue.s', 'brfalse', 'brfalse.s'):
        v = pop()[0]; t = idx[arg]
        nxt = [t if ((v != 0) == op.startswith('brtrue')) else i + 1] if isinstance(v, int) else [t, i + 1]
    elif re.match(r'(beq|bne\.un|blt|ble|bgt|bge)(\.un)?(\.s)?$', op):
        y, x = pop(2); t = idx[arg]
        if isinstance(x, int) and isinstance(y, int):
            base = op.split('.')[0]
            r = {'beq': x == y, 'bne': x != y, 'blt': x < y, 'ble': x <= y, 'bgt': x > y, 'bge': x >= y}[base]
            nxt = [t if r else i + 1]
        else: nxt = [t, i + 1]
    elif op in ('ceq', 'cgt', 'clt', 'cgt.un', 'clt.un'):
        y, x = pop(2)
        s.append(int({'ceq': x == y, 'cgt': x > y, 'clt': x < y, 'cgt.un': x > y, 'clt.un': x < y}[op]) if isinstance(x, int) and isinstance(y, int) else U)
    elif op == 'switch':
        v = pop()[0]; ts = [idx[x] for x in arg.split(',')]
        nxt = [ts[v] if 0 <= v < len(ts) else i + 1] if isinstance(v, int) else ts + [i + 1]
    elif op in ('ret', 'throw'): nxt = []
    elif op == 'dup':
        v = pop()[0]; s += [v, v]
    elif op == 'pop': pop()
    elif op in ('add', 'sub', 'mul', 'div', 'rem', 'and', 'or', 'xor', 'shl', 'shr', 'div.un', 'rem.un', 'shr.un'):
        y, x = pop(2)
        if isinstance(x, int) and isinstance(y, int) and op in ('add', 'sub', 'mul', 'and', 'or', 'xor'):
            s.append({'add': x + y, 'sub': x - y, 'mul': x * y, 'and': x & y, 'or': x | y, 'xor': x ^ y}[op])
        else:
            s.append(U)
    elif op.startswith('conv.i') or op.startswith('conv.u'):
        v = pop()[0]; s.append(v if isinstance(v, int) else U)
    elif op.startswith('conv.') or op in ('neg', 'not', 'ldlen', 'ldind.r4', 'ldind.i4', 'ldind.u1', 'ldind.i1', 'ldind.i2', 'ldind.u2', 'ldind.ref', 'ldind.r8', 'castclass', 'isinst', 'box', 'unbox.any'):
        pop(); s.append(U)
    elif op.startswith('ldc.r') or op.startswith('ldloca') or op in ('ldnull', 'ldstr', 'ldtoken', 'ldsflda', 'ldftn', 'sizeof'):
        s.append(U)
    elif op in ('ldflda',):
        pop(); s.append(U)
    elif op.startswith('ldelem'):
        pop(2); s.append(U)
    elif op.startswith('stelem'):
        pop(3)
    elif op == 'stfld' or op.startswith('stind'):
        pop(2)
    elif op == 'stsfld' or op == 'initobj':
        pop()
    elif op in ('nop', 'volatile.', 'constrained.', 'readonly.'):
        pass
    elif op == 'newobj':
        m = re.search(r'\((.*)\)$', arg); n = 0 if not m or not m.group(1) else m.group(1).count(',') + 1
        pop(n); s.append(U)
    elif op == 'newarr':
        pop(); s.append(U)
    else:
        s = []
    st2 = tuple(s[-6:]); lt = tuple(sorted(L.items()))
    for n in nxt: work.append((n, st2, lt))
prev = None
for i in sorted(reach):
    off = int(ins[i][0][3:], 16)
    if a <= off <= b:
        if prev is not None and i != prev + 1: print('   ...')
        t = ins[i][2]
        for p, r in [(r'System\.', ''), (r'Terraria\.NPC/Spawner::', 'S.'), (r'Terraria\.Utilities\.UnifiedRandom Terraria\.Main::rand', 'rand'), (r'Terraria\.Utilities\.UnifiedRandom::', 'R.'), (r'Terraria\.', ''), (r'Tile\[0\.\.\.,0\.\.\.\]::Get\(Int32,Int32\)', 'Tile[x,y]'), (r'Tile\[0\.\.\.,0\.\.\.\] Main::tile', 'Main.tile')]:
            t = re.sub(p, r, t)
        print(f"{ins[i][0][3:]} {ins[i][1]} {t}")
        prev = i
print('reachable', len(reach), file=sys.stderr)
