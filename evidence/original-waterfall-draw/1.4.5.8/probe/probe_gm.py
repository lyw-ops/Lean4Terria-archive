from projlib import *
s = CStream(); setup_native(s, [], stand=2055, floor=296)
for f in ("gameMenu", "gamePaused", "dedServ", "netMode", "SmartCursorWanted_Mouse", "SmartInteractProj"):
    s.gets(f, "Terraria.Main", f, "bool" if f not in ("netMode", "SmartInteractProj") else "i32")
s.callm2("smart", "static", "get_SmartCursorIsUsed", [], ret="bool", static_type="Terraria.Main")
res, _ = run_named("probe_gm", s); print({k: v for k, v in res if k != "info"})
