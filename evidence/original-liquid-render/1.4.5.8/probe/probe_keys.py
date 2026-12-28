import json
from uilib import *
s = CStream(); host_base(s)
for f in ("FavoriteKey",):
    sf2reg(s, "Terraria.Main", f); s.callm2(f, "reg", "ToString", [], ret="str")
s.callm2("invb", "maininst", "get_Item", [], ret="str") if False else None
sf2reg(s, "Terraria.Main", "instance"); regf(s, "invBottom"); s.callm2("invBottom", "reg", "ToString", [], ret="str")
for f in ("DisableLeftShiftTrashCan", "DisableQuickTrash"):
    s.gets(f, "Terraria.UI.ItemSlot+Options", f, "bool")
for f in ("TransferToChest", "TransferFromChest", "TransferToBackpack", "Unequip"):
    sf2reg(s, "Terraria.UI.ItemSlot+AlternateClickAction", f); regf(s, "cursorOverride"); s.callm2("aca." + f, "reg", "ToString", [], ret="str")
for k in range(7):
    sf2reg(s, "Terraria.UI.ChestUI", "ButtonScale"); s.callm2("_x", "reg", "GetValue", [("i32", k)], ret="str") if False else None
res, _ = run_named("probe_keys", s); r = {k: (v["ret"] if isinstance(v, dict) else v) for k, v in res if k not in ("info",)}
print(r); json.dump(r, open("work/ui_constants.json", "w"), indent=1)
