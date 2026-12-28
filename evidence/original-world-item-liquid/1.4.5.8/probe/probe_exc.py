from projlib import *
f = Session([(0, 4131, 1)], box=(2050, 288, 2062, 297), name="probe_exc", chests=True, stand=2055, floor=296)
for _ in range(5): f.tick("settle")
f.tick("use", {"MouseLeft"}, ("px", 33000, 4650))
s = f.s; proj_reg(s, 0); s.callm2("u", "reg", "Update", [("i32", 0)])
f.run()
