from projlib import *
f = Session([(0, 4131, 1)], box=(2050, 288, 2062, 297), name="probe_use3", chests=True, stand=2055, floor=296)
f.proj_update = True
for _ in range(5): f.tick("settle")
f.tick("use", {"MouseLeft"}, ("px", 33000, 4650))
for _ in range(3): f.tick("idle", (), ("px", 33000, 4650))
s = f.s
for i in range(1000): proj_reg(s, i); regfield(s, "a%d" % i, "active", "bool")
s.gets("np", "Terraria.Main", "ProjectileUpdateLoopIndex", "i32")
f.run(); r = dict(f.res)
print([i for i in range(1000) if r["a%d" % i]])
