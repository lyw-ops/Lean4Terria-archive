from banklib import *
s = CStream(); setup_native(s, [(11, 3507, 1), (12, 1, 1), (13, 205, 1), (14, 4131, 1)], stand=2055, floor=296)
for k in (11, 12, 13, 14): item_field(s, "inventory", k, "maxStack", "ms%d" % k)
s.callm2("canstack", "static", "CanStack", [], ret="bool", static_type="Terraria.Item") if False else None
res, _ = run_named("probe_ms", s); print({k: v["ret"] for k, v in res if k.startswith("ms")})
