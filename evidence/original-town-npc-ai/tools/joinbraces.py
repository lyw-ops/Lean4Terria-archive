"""Join a line that opens an unclosed '{' with its continuation lines when those sit at or left of that '{'
(Lean 4.35 rejects them). usage: joinbraces.py FILE"""
import sys
p = sys.argv[1]; L = open(p).read().split('\n'); out = []; i = 0
while i < len(L):
    line = L[i]
    depth = line.count('{') - line.count('}')
    if depth > 0 and i + 1 < len(L) and not line.lstrip().startswith(('--', '/-', '*')):
        col = line.rfind('{'); nxt = L[i + 1]; ind = len(nxt) - len(nxt.lstrip())
        if nxt.strip() and ind <= col and not nxt.lstrip().startswith('--'):
            j = i; acc = line
            while depth > 0 and j + 1 < len(L):
                j += 1; acc = acc.rstrip() + ' ' + L[j].strip(); depth += L[j].count('{') - L[j].count('}')
            out.append(acc); i = j + 1; continue
    out.append(line); i += 1
open(p, 'w').write('\n'.join(out))
