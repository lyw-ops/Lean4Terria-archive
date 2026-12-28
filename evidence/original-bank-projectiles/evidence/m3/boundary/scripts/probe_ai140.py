"""eb_far_fly up to t139, then one direct Projectile.AI() on slot 0 (no HandleMovement): the vanilla AI output."""
from capture import *
from capture_chester import SC, hook, ML
sc = SC["eb_far_fly"]
script = sc["script"][:]; script[-1] = ("wait", (), ML, 139 - 50)
def after(s, p):
    pass
f = Session([(0, 5098, 1)], 2055, 296, (2050, 286, 2064, 297), "probe_ai140", chests=True, pre=None)
f.proj_update = True
steps = []
for st in script:
    for _ in range(st[3]): steps.append(st)
for k, st in enumerate(steps):
    last = k == len(steps) - 1
    def ap(s, p, last=last):
        if last:
            proj_snap(s, "pre", 0)
            proj_reg(s, 0); s.callm2("ai", "reg", "AI", [])
            proj_snap(s, "post", 0)
    f.tick(st[0], st[1], st[2], extra=st[4] if len(st) > 4 else None, after_proj=ap)
box0, ticks = f.run(); r = dict(f.res)
for tag in ("pre", "post"):
    o = parse_proj(r, tag); print(tag, o["position"], o["velocity"], o["position_bits"], o["velocity_bits"], o["frame"], o["frameCounter"], o["ai"][:2])
