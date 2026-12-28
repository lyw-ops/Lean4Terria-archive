import sys
f, a, b = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16)
for l in open(f):
    t = l.split()
    if t and t[0].startswith('IL_'):
        o = int(t[0][3:], 16)
        if a <= o <= b: print(l.rstrip()[:115])
