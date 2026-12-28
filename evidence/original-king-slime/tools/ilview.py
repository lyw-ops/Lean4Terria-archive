"""Compact view of a Cecil IL dump range: python3 ilview.py FILE START END"""
import re, sys
path, a, b = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16)
rep = [(r'System\.', ''), (r'Terraria\.NPC/Spawner::', 'S.'), (r'Terraria\.Utilities\.UnifiedRandom Terraria\.Main::rand', 'rand'),
       (r'Terraria\.Utilities\.UnifiedRandom::', 'R.'), (r'Terraria\.', ''), (r'Microsoft\.Xna\.Framework\.', ''),
       (r'Tile\[0\.\.\.,0\.\.\.\]::Get\(Int32,Int32\)', 'Tile[x,y]'), (r'Tile\[0\.\.\.,0\.\.\.\] Main::tile', 'Main.tile')]
for l in open(path).read().splitlines()[1:]:
    m = re.match(r'IL_([0-9a-f]+): (.*)', l)
    if not m: continue
    off = int(m.group(1), 16)
    if a <= off <= b:
        s = m.group(2)
        for p, r in rep: s = re.sub(p, r, s)
        print(f"{m.group(1)} {s}")
