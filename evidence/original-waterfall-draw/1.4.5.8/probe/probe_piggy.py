from banklib import *
f = Session([(0, 87, 3), (1, 36, 1)], box=(2048, 286, 2068, 297), name="probe_piggy", chests=True, stand=2055, floor=296)
for _ in range(10): f.tick("settle")
for _ in range(12): f.tick("piggy_floor_2060", {"MouseLeft"}, (2060, 295))
for _ in range(12): f.tick("piggy_floor_2062", {"MouseLeft"}, (2061, 295))
f.tick("sel_bench", {"Hotbar2"})
for _ in range(3): f.tick("idle")
for _ in range(12): f.tick("bench", {"MouseLeft"}, (2060, 295))
f.tick("sel_piggy", {"Hotbar1"})
for _ in range(3): f.tick("idle")
for _ in range(12): f.tick("piggy_on_bench", {"MouseLeft"}, (2060, 294))
box0, ticks = f.run(); out = export(f.name, "", (2048, 286, 2068, 297), box0, ticks, "work/probe_piggy.json")
for t in out["ticks"]:
    ch = {k: v for k, v in t["tiles_changed"].items() if not v[1].startswith(("2@", "0@"))}
    if ch or t["phase"].startswith("sel"): print(t["t"], t["phase"], t["inventory"], ch)
