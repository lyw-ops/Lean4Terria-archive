"""Compact a sliced IL listing: drop folded branches together with the constant/type pushes feeding them."""
import re, sys
rows=[]
for line in open(sys.argv[1]):
    if line.startswith("#"): continue
    if line.strip()=="...": rows.append(None); continue
    m=re.match(r"\s+IL_([0-9a-f]+)\s+(\S+)\s*(.*?)(\s+; FOLDED .*)?$", line.rstrip("\n"))
    rows.append((m.group(1).lstrip("0") or "0", m.group(2), m.group(3).strip(), bool(m.group(4))))
out=[]
FEED=re.compile(r"^(ldarg\.0|ldfld|ldc\.i4.*|ldloc.*|ceq|cgt|clt)$")
for r in rows:
    if r is None:
        if out and out[-1]!="|": out.append("|")
        continue
    off,op,arg,folded=r
    if folded:
        while out and out[-1]!="|" and FEED.match(out[-1][1]) and (out[-1][1]!="ldfld" or "P.type" in out[-1][2] or "Projectile::type" in out[-1][2]): out.pop()
        continue
    out.append((off,op,arg))
def fmt(t):
    if t=="|": return "|"
    off,op,arg=t; s=(op+" "+arg).strip()
    for a,b in (("Terraria.Projectile::","P."),("Terraria.Entity::","E."),("Microsoft.Xna.Framework.",""),("Terraria.Main::","Main."),("Terraria.Player::","Pl."),
                ("Vector2::","V."),("Terraria.Collision::","Col."),("ldarg.0","a0"),("ldfld ","f "),("ldflda ","fa "),("stfld ","sf "),("ldsfld ","sg "),("ldc.r4 ","r "),("ldc.i4 ","i "),
                ("ldloc.s ","l"),("stloc.s ","s"),("ldloc ","l"),("stloc ","s"),("ldloca.s ","la"),("callvirt ","cv "),("call ","c "),("IL_0","@"),("IL_","@")):
        s=s.replace(a,b)
    return off+":"+s
lines=[fmt(t) for t in out]
res=[]
for l in lines:
    if l=="|" and res and res[-1]=="|": continue
    res.append(l)
print("\n".join(res))
