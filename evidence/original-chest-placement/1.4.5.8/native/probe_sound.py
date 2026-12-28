from banklib import *
s = CStream(); host_base(s)
N = ["Dig", "MenuOpen", "MenuClose", "MenuTick", "Unlock"]
for n in N: s.gets(n, "Terraria.ID.SoundID", n, "i32")
res, _ = run_named("probe_sound", s); print({k: v for k, v in res if k in N})
