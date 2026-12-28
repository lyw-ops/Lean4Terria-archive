from banklib import *
s = CStream(); host_base(s)
s.callm2("lang", "sfield", "SetLanguage", [("i32", 1)], static_type="Terraria.Localization.LanguageManager", static_field="Instance")
for n in ("LootAll", "DepositAll", "QuickStack", "Restock", "Sort", "RenameChest", "RenameChestCancel", "Count"): s.gets("id." + n, "Terraria.UI.ChestUI+ButtonID", n, "i32")
s.gets("invBottom", "Terraria.Main", "invBottom", "i32") if False else None
for k in (29, 30, 31, 47, 61, 63, 82, 122):
    sf2reg(s, "Terraria.Lang", "inter"); regidx(s, k); s.callm2("inter%d" % k, "reg", "get_Value", [], ret="str")
res, _ = run_named("probe_ui", s); print({k: (v["ret"] if isinstance(v, dict) else v) for k, v in res if k != "info"})
