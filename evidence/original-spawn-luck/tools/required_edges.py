"""List the conditional-branch directions every CFG path from IL_0000 to TARGET must take.
Usage: required_edges.py FILE.il TARGET   (prints branch instruction, required successor)"""
import re, sys
from collections import deque
path, target = sys.argv[1], sys.argv[2]
ins = []
for l in open(path).read().splitlines()[1:]:
    m = re.match(r'(IL_[0-9a-f]+): (\S+)\s*(.*)', l)
    if m: ins.append(m.groups())
idx = {a: i for i, (a, _, _) in enumerate(ins)}
succ = []
for i, (a, op, arg) in enumerate(ins):
    if op in ('ret', 'throw', 'rethrow'): s = []
    elif op in ('br', 'br.s', 'leave', 'leave.s'): s = [idx[arg]]
    elif op == 'switch': s = [idx[x] for x in arg.split(',')] + [i + 1]
    elif op.startswith(('b',)) and arg.startswith('IL_'): s = [idx[arg], i + 1]
    else: s = [i + 1]
    succ.append(s)
T = idx[target]
def reach(skip):
    seen = {0}; q = deque([0])
    while q:
        u = q.popleft()
        if u == T: return True
        for v in succ[u]:
            if (u, v) == skip or v in seen: continue
            seen.add(v); q.append(v)
    return False
# only branches that lie on some path to T
seen = {0}; q = deque([0])
while q:
    u = q.popleft()
    for v in succ[u]:
        if v not in seen: seen.add(v); q.append(v)
rev = {}
for u in seen:
    for v in succ[u]: rev.setdefault(v, []).append(u)
back = {T}; q = deque([T])
while q:
    v = q.popleft()
    for u in rev.get(v, []):
        if u not in back: back.add(u); q.append(u)
for u in sorted(seen & back):
    if len(succ[u]) == 2:
        for v in succ[u]:
            if not reach((u, v)):
                other = [w for w in succ[u] if w != v][0]
                # removing edge u->v kills reachability: path must go u->v
                print(f"{ins[u][0]} {ins[u][1]} {ins[u][2][:40]:40s} must go to {ins[v][0]}  (context: {ins[u-1][1]} {ins[u-1][2][:60]})")
