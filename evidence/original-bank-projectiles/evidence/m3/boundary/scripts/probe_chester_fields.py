"""Projectile 960 defaults that the AI/movement read: correctSlopeCollision, decidesManualFallThrough, width/height,
extraUpdates, ignoreWater, manualDirectionChange, netImportant; Main.projPet[960]."""
from capture import *
f = Session([(0, 5098, 1)], 2055, 296, (2050, 286, 2064, 297), "probe_chester_fields", chests=True)
f.proj_update = True
def ap(s, p):
    for name, kind in (("correctSlopeCollision", "bool"), ("decidesManualFallThrough", "bool"), ("width", "i32"), ("height", "i32"),
                       ("extraUpdates", "i32"), ("ignoreWater", "bool"), ("manualDirectionChange", "bool"), ("stepSpeed", "f32"),
                       ("gfxOffY", "f32"), ("oldPosition", "vec2")):
        proj_reg(s, 0); regfield(s, "y." + name, name, kind)
for st in [("settle", (), ("px", 32700, 4715), 5), ("use", {"MouseLeft"}, ("px", 32700, 4715), 1), ("stand", (), ("px", 32700, 4715), 2)]:
    for _ in range(st[3]): f.tick(st[0], st[1], st[2], after_proj=ap)
box0, ticks = f.run()
for t in ticks[5:]: print(t["phase"], t.get("after_proj"))
