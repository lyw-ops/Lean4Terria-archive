"""Static vanilla tables for the report: Main.projFrames, Main.projPet, ProjectileID.Sets, item defaults."""
import json
from projlib import *
s = CStream(); setup_native(s, [(0, 4131, 1), (1, 5325, 1), (2, 3213, 1), (3, 5098, 1)], 2055, 296)
s.dump_arr("pf", "Terraria.Main", "projFrames", "int")
s.dump_arr("pet", "Terraria.Main", "projPet", "bool")
for k in range(4):
    for f, kind in (("type", "i32"), ("useTime", "i32"), ("useAnimation", "i32"), ("useStyle", "i32"), ("shoot", "i32"), ("shootSpeed", "f32"),
                    ("buffType", "i32"), ("autoReuse", "bool"), ("noMelee", "bool"), ("rare", "i32"), ("value", "i32"), ("width", "i32"), ("height", "i32"),
                    ("maxStack", "i32"), ("holdStyle", "i32")):
        sf2reg(s, "Terraria.Main", "player"); regidx(s, 1); regf(s, "inventory"); regidx(s, k); regfield(s, "i%d.%s" % (k, f), f, kind)
    sf2reg(s, "Terraria.Main", "player"); regidx(s, 1); regf(s, "inventory"); regidx(s, k); regf(s, "UseSound"); s.callm2("i%d.UseSound" % k, "reg", "ToString", [], ret="str")
res, _ = run_named("probe_consts", s); r = dict(res)
print(len(r["pf"]), {t: r["pf"][t] for t in (525, 734, 960)}, r["pet"][:5] if r["pet"] else r["pet"])
for k in range(4): print({kk.split(".", 1)[1]: v for kk, v in r.items() if kk.startswith("i%d." % k)})
