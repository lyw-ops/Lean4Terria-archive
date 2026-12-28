#!/usr/bin/env python3
"""Scan every 1.4.5.8 item type (1..ItemID.Count-1) for uniqueStack / questItem / non-9999 maxStack -> work/item_scan.json"""
import json
from voidlib import *
N = 6196
s = new_session()
for t in range(1, N):
    s.setinv(0, t, 1)
    for f in ("uniqueStack", "questItem", "maxStack", "ammo", "notAmmo"): item_field(s, "inventory", 0, f, "%d.%s" % (t, f))
    player_reg(s); regf(s, "inventory"); regidx(s, 0); s.callm2("%d.cfe" % t, "reg", "CanFillEmptyAmmoSlot", [], ret="bool")
    player_reg(s); regf(s, "inventory"); regidx(s, 0); s.callm2("%d.fit" % t, "reg", "FitsAmmoSlot", [], ret="bool")
s.dump_arr("isapickup", "Terraria.ID.ItemID+Sets", "IsAPickup", "bool")
r, _ = run_session("scan_unique", s)
uniq = [t for t in range(1, N) if r["%d.uniqueStack" % t]["ret"] == "True"]
quest = [t for t in range(1, N) if r["%d.questItem" % t]["ret"] == "True"]
ms = {t: int(r["%d.maxStack" % t]["ret"]) for t in range(1, N) if int(r["%d.maxStack" % t]["ret"]) != 9999}
ammo = [t for t in range(1, N) if int(r["%d.ammo" % t]["ret"]) > 0 and r["%d.notAmmo" % t]["ret"] != "True"]
fit = [t for t in range(1, N) if r["%d.fit" % t]["ret"]]
cfe_fit = [t for t in fit if r["%d.cfe" % t]["ret"]]
pick = [x for x in r["isapickup"] if not isinstance(x, tuple)]
json.dump(dict(isAPickup=pick, item_count=N, uniqueStack=uniq, questItem=quest, maxStack_not_9999=ms, ammoPickup=ammo, fitsAmmoSlot=fit,
               fitsAmmoSlot_and_canFillEmptyAmmoSlot=cfe_fit), open("work/item_scan.json", "w"), indent=0)
print("IsAPickup", pick); print("ammoPickup", len(ammo), "fitsAmmoSlot", len(fit), "fits&canFillEmpty", len(cfe_fit))
print("uniqueStack", uniq); print("questItem", len(quest), quest[:5], quest[-5:]); print("maxStack!=9999", ms)
