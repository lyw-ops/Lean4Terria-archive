import sys,re
lo,hi=int(sys.argv[1],16),int(sys.argv[2],16)
out=[]
for line in open(sys.argv[3] if len(sys.argv) > 3 else "../probe/il/Proj.AI_026.il"):
    m=re.match(r"\s+IL_([0-9a-f]+)\s+(.*)$",line.rstrip())
    if not m: continue
    o=int(m.group(1),16)
    if lo<=o<=hi:
        s=re.sub(r"\s+"," ",m.group(2))
        for a,b in (("Terraria.Projectile::","P."),("Terraria.Entity::","E."),("Microsoft.Xna.Framework.",""),("Terraria.Main::","Main."),("Vector2::","V."),("Terraria.WorldGen::","WG.")): s=s.replace(a,b)
        out.append("%x:%s"%(o,s))
print(" | ".join(out))
