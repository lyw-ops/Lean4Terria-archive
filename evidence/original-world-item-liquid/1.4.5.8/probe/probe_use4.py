from projlib import *
f = Session([(0, 4131, 1)], box=(2050, 288, 2062, 297), name="probe_use4", chests=True, stand=2055, floor=296)
f.proj_update = True
def pre(s, p):
    for i in range(3): proj_reg(s, i); regfield(s, p + "a%d" % i, "active", "bool"); proj_reg(s, i); regfield(s, p + "t%d" % i, "type", "i32"); proj_reg(s, i); regfield(s, p + "tl%d" % i, "timeLeft", "i32")
    s.gets(p + "nm", "Terraria.Main", "netMode", "i32")
for _ in range(5): f.tick("settle", extra=pre, after_proj=pre)
f.tick("use", {"MouseLeft"}, ("px", 33000, 4650), extra=pre, after_proj=pre)
for _ in range(3): f.tick("idle", (), ("px", 33000, 4650), extra=pre, after_proj=pre)
box0, ticks = f.run()
for t in ticks[4:]: print(t["phase"], t.get("extra"), t.get("after_proj"))
