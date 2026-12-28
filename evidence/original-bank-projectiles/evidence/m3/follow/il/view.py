"""Readable view of the sliced IL: drops only folded type tests (ldarg.0/ldfld type/ldc/branch, ldloc 13/ldc/branch);
other folded branches stay with their decision.  usage: view.py <from hex> <to hex>"""
import re, sys
rows=[]
for line in open(sys.argv[3] if len(sys.argv) > 3 else "ai026_960.il"):
    if line.startswith("#"): continue
    if line.strip()=="...": rows.append(None); continue
    m=re.match(r"\s+IL_([0-9a-f]+)\s+(\S+)\s*(.*?)(?:\s+; FOLDED (.*))?$", line.rstrip("\n"))
    rows.append([int(m.group(1),16), m.group(2), m.group(3).strip(), m.group(4)])
keep=[True]*len(rows)
for i,r in enumerate(rows):
    if r and r[3]:
        j=i-1; feed=[]
        while j>=0 and rows[j] and len(feed)<4 and re.match(r"ldarg\.0|ldfld|ldc\.i4|ldloc\.s|sub|ceq", rows[j][1]) and (rows[j][1]!="ldfld" or rows[j][2].endswith(("::type","::aiStyle"))):
            feed.append(j); j-=1
        if any(rows[k][1]=="ldc.i4" for k in feed) and (any(rows[k][2].endswith(("::type","::aiStyle")) for k in feed) or any(rows[k][1]=="ldloc.s" for k in feed)):
            keep[i]=False
            for k in feed: keep[k]=False
lo,hi=int(sys.argv[1],16),int(sys.argv[2],16)
S=[("Terraria.Projectile::","P."),("Terraria.Entity::","E."),("Microsoft.Xna.Framework.",""),("Terraria.Main::","Main."),("Terraria.Player::","Pl."),("Vector2::","V."),("Terraria.Collision::","Col."),("System.Math::","Math.")]
out=[]; gap=False
for i,r in enumerate(rows):
    if r is None or not keep[i]: gap=True; continue
    if not (lo<=r[0]<=hi): continue
    if gap and out: out.append("~")
    gap=False
    s="%x:%s %s"%(r[0],r[1],r[2])
    for a,b in S: s=s.replace(a,b)
    if r[3]: s+=" {%s}"%r[3]
    out.append(s.strip())
print(" | ".join(out))
