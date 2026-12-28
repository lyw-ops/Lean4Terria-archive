import sys, collections
from gglib import *
NCU = "Terraria.GameContent.UI.NewCraftingUI"
name = sys.argv[1]
s, world = build(name)
s.callm2("setlang", "sfield", "SetLanguage", [("i32", 1)], static_type="Terraria.Localization.LanguageManager", static_field="Instance")
sizes, fonts = client_assets(s)
s.callstatic("Terraria.Map.MapHelper", "Initialize"); craftlib.bestiary_placeholder(s)
device_spritebatch(s, 1120, 704); game_time(s)
ui_zoom(s, 1120, 704, 1.0, (5, 5))
s.callstatic("Terraria.Recipe", "UpdateRecipeList")
s.callm2("open", "static", "NPCChatText_GuideReverseCrafting", [], static_type="Terraria.Main")
s.callm2("vis", "static", "get_Visible", [], ret="bool", static_type=NCU)
sf2reg(s, "Terraria.Main", "gameTimeCache"); stash(s, 30)
s.callm2("upd", "static", "UpdateUI", [("slot", 30)] if False else [], static_type=NCU) if False else None
reset_spritebatch(s, 10); unstash(s, 10); stash(s, 31)
s.callm2("draw", "static", "DrawUI", [("reg", None)], static_type=NCU) if False else None
unstash(s, 10); callstatic_aq(s, "draw", NCU + ", TerrariaServer", "DrawUI", [("slot", 10)])
unstash(s, 10); sbdump(s, "sprites")
res, log = run_named(name, s); os.remove(world)
flat = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in res)
print("visible", flat.get("vis"))
sp = flat.get("sprites", [])
print(len(sp), "sprites"); print(collections.Counter(x["tex"] for x in sp).most_common(40))
open("work/trial.log", "w").write(log)
import struct as _s
f = lambda b: _s.unpack("<f", _s.pack("<I", b))[0]
rows = []
for i, x in enumerate(sp):
    v = [f(b) for b in x["f"]]
    rows.append("%3d %-40s src(%g,%g,%g,%g) dst(%g,%g,%g,%g) org(%g,%g) rot(%g,%g) c=%08x e=%d" % ((i, x["tex"][-40:]) + tuple(v[:12]) + (x["color"], x["effects"])))
open("work/trial_sprites.txt", "w").write("\n".join(rows))
