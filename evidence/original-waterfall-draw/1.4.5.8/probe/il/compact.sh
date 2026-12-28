#!/bin/bash
# compact view: drop null-tile re-create boilerplate, shorten names
python3 - "$1" <<'PY'
import sys,re
L=[l.rstrip("\n") for l in open(sys.argv[1])]
out=[]
i=0
while i<len(L):
    l=L[i]
    # pattern: stloc X / ldloc X / brtrue.s / newobj Tile ctor / stloc / ldsfld tile / ... / call Set
    if "newobj     Terraria.Tile::.ctor()" in l:
        # drop until Set call
        j=i
        while j<len(L) and "Set(int,int,Tile)" not in L[j]: j+=1
        # also drop preceding ldloc/brtrue.s
        while out and re.search(r"(ldloc|brtrue\.s)", out[-1]) and not "stloc" in out[-1]: out.pop()
        i=j+1; continue
    s=l.replace("Terraria.WaterfallManager::","WM.").replace("Terraria.Main::","Main.").replace("Terraria.Tile::","T.").replace("Microsoft.Xna.Framework.","").replace("typespec::Get(int,int)","tile[,]").replace("Terraria.","")
    s=re.sub(r"\s+"," ",s).strip()
    out.append(s)
    i+=1
print("\n".join(out))
PY
