#!/usr/bin/env python3
"""work/{items_*,env,tiles}.json (cp_dump.py) -> Lean4Terria/OriginalForestGuideCraftGridCatalog/Data.lean.

Static item metadata only: numbers, flags, language KEYS and set memberships of the vanilla runtime. No display text.
Record format (parsed by OriginalForestGuideCraftGridCatalog.parseData):
  I t NAMEKEY TIPKEY FIELD=VALUE ...   one item type; TIPKEY "-" when Lang._itemTooltipCache[t] has no text;
                                      fields not listed hold the defaults of FIELDS below
  S NAME id id ...                    a bool set (true indices)
  T tile style KEY                    Lang._mapLegendCache key GetRecipeRequirementsText shows for the tile
  K NAME value                        a constant
  C t src                             ItemID.Sets.TextureCopyLoad[t] = src (AssetInitializer.LoadTextures)
  R t type                            Item.SetDefaults(t) leaves item.type = type (0: air)
  A t count,ticks,frame,counter,pp,na Main.itemAnimations[t] of such a redirected slot
usage: gen_data.py ../work OUT.lean"""
import sys, os, json, glob, hashlib

# name, default, json field
FIELDS = [("damage", 0), ("crit", 0), ("useAnimation", 0), ("useStyle", 0), ("shoot", 0), ("mountType", -1),
          ("buffType", 0), ("buffTime", 0), ("fishingPole", 0), ("bait", 0), ("headSlot", -1), ("bodySlot", -1),
          ("legSlot", -1), ("tileWand", -1), ("defense", 0), ("pick", 0), ("axe", 0), ("hammer", 0), ("tileBoost", 0),
          ("healLife", 0), ("healMana", 0), ("mana", 0), ("createTile", -1), ("createWall", -1), ("ammo", 0),
          ("useAmmo", 0), ("rare", 0), ("alpha", 0), ("glowMask", -1), ("tooltipContext", -1), ("prefix", 0)]
FLAGS = ["consumable", "material", "accessory", "vanity", "social", "hasVanityEffects", "melee", "ranged", "magic",
         "summon", "notAmmo", "questItem", "expert", "chlorophyteExtractinatorConsumable", "favorited", "buyOnce",
         "wornArmor"]
SETS = [("projHook", "Terraria.Main.projHook"), ("lightPet", "Terraria.Main.lightPet"),
        ("vanityPet", "Terraria.Main.vanityPet"), ("tileFrameImportant", "Terraria.Main.tileFrameImportant"),
        ("isAWhip", "Terraria.ID.ProjectileID+Sets.IsAWhip"), ("isWellFed", "Terraria.ID.BuffID+Sets.IsWellFed"),
        ("cart", "Terraria.ID.MountID+Sets.Cart"), ("placeTileOnAltUse", "Terraria.ID.ItemID+Sets.PlaceTileOnAltUse"),
        ("isWireableStatue", "Terraria.ID.ItemID+Sets.IsWireableStatue"),
        ("usesCursedByPlanteraTooltip", "Terraria.ID.ItemID+Sets.UsesCursedByPlanteraTooltip"),
        ("rapidAttackBonusDamage", "Terraria.ID.ItemID+Sets.RapidAttackBonusDamage"),
        ("bossBag", "Terraria.ID.ItemID+Sets.BossBag"),
        ("isRangedSpecialistWeapon", "Terraria.ID.ItemID+Sets.IsRangedSpecialistWeapon"),
        ("isArrow", "Terraria.ID.AmmoID+Sets.IsArrow"), ("isBullet", "Terraria.ID.AmmoID+Sets.IsBullet"),
        ("isSpecialist", "Terraria.ID.AmmoID+Sets.IsSpecialist"),
        ("isATrigger", "Terraria.ID.TileID+Sets+Wiring.IsATrigger"),
        ("isAMechanism", "Terraria.ID.TileID+Sets+Wiring.IsAMechanism"),
        ("itemIconPulse", "Terraria.ID.ItemID+Sets.ItemIconPulse"), ("trapSigned", "Terraria.ID.ItemID+Sets.TrapSigned"),
        ("drawUnsafeIndicator", "Terraria.ID.ItemID+Sets.DrawUnsafeIndicator")]

def f32(bits): return bits

def main():
    work, out = sys.argv[1], sys.argv[2]
    it = {}
    srcs = sorted(glob.glob(os.path.join(work, "items_*.json")))
    for f in srcs: it.update(json.load(open(f)))
    env = json.load(open(os.path.join(work, "env.json")))
    tiles = json.load(open(os.path.join(work, "tiles.json")))
    tipkeys = json.load(open(os.path.join(work, "tipkeys.json")))   # Lang._itemTooltipCache[t]._text.Key
    count = env["w.Count"]
    L = ["K count %d" % count, "K ammoArrow %d" % env["p.ammoArrow"], "K ammoStake %d" % env["p.ammoStake"]]
    for name, key in SETS:
        ids = [x for x in env["set." + key] if not isinstance(x, list)]
        L.append("S %s %s" % (name, " ".join(map(str, ids))))
    copy = [x for x in env["map.ItemID.Sets.TextureCopyLoad"] if not isinstance(x, list)]
    for i, src in enumerate(copy):
        if src != -1: L.append("C %d %d" % (i, src))
    for t, st in tiles["pairs"]:
        L.append("T %d %d %s" % (t, st, tiles["t%d.%d.key" % (t, st)]))
    for t in range(1, count):
        p = "i%d." % t
        if it[p + "type"] != t:              # SetDefaults(t) leaves another type (deprecated / removed ids)
            L.append("R %d %d" % (t, it[p + "type"]))
            if it[p + "noAnimation"] is False:     # Main.itemAnimations is indexed by the slot
                assert it[p + "anim.kind"] == "Terraria.DataStructures.DrawAnimationVertical", t
                L.append("A %d %d,%d,%d,%d,%d,%d" % (t, it[p + "anim.FrameCount"], it[p + "anim.TicksPerFrame"],
                         it[p + "anim.Frame"], it[p + "anim.FrameCounter"], int(it[p + "anim.PingPong"]),
                         int(it[p + "anim.NotActuallyAnimating"])))
            continue
        assert it[p + "bestiaryNotes"] == "", t
        tip = "-" if it[p + "tooltipNull"] else tipkeys[p + "tooltipKey"]
        parts = ["I", str(t), it[p + "nameKey"], tip]
        for name, d in FIELDS:
            if it[p + name] != d: parts.append("%s=%d" % (name, it[p + name]))
        fl = [f for f in FLAGS if it[p + f]]
        if fl: parts.append("flags=" + ",".join(fl))
        if it[p + "knockBack"] != 0: parts.append("knockBack=%d" % it[p + "knockBack"])
        if it[p + "tipDamageMul"] != 0x3F800000: parts.append("tipDamageMul=%d" % it[p + "tipDamageMul"])
        c = it[p + "color"]
        import re
        r, g, b, a = map(int, re.match(r"\{R:(\d+) G:(\d+) B:(\d+) A:(\d+)\}", c).groups())
        if (r, g, b, a) != (0, 0, 0, 0): parts.append("color=%d" % (r | g << 8 | b << 16 | a << 24))
        if it[p + "noAnimation"] is False:
            kind = it[p + "anim.kind"]
            if kind == "Terraria.DataStructures.DrawAnimationVertical":
                parts.append("anim=%d,%d,%d,%d,%d,%d" % (it[p + "anim.FrameCount"], it[p + "anim.TicksPerFrame"],
                             it[p + "anim.Frame"], it[p + "anim.FrameCounter"], int(it[p + "anim.PingPong"]),
                             int(it[p + "anim.NotActuallyAnimating"])))
            else:
                parts.append("animKind=%s,%d" % (kind.split(".")[-1], it[p + "anim.FrameCount"]))
        if it.get(p + "sets.0.descKey"):
            parts.append("setBonus=%s,%d,%d,%d,%d" % (it[p + "sets.0.descKey"], it[p + "sets.0.primary"],
                         it[p + "sets.0.Head"], it[p + "sets.0.Body"], it[p + "sets.0.Legs"]))
        L.append(" ".join(parts))
    text = "\n".join(L) + "\n"
    assert '"' not in text and "\\" not in text
    shas = ", ".join("%s %s" % (os.path.basename(f), hashlib.sha256(open(f, "rb").read()).hexdigest()[:16])
                     for f in srcs + [os.path.join(work, x) for x in ("env.json", "tiles.json", "tipkeys.json")])
    lean = '''/-!
Generated by `.lake/original-forest-guide-grid/1.4.5.8/catalog-production/probe/gen_data.py` from the vanilla
Terraria 1.4.5.8 runtime dump of `cp_dump.py` (`Item.SetDefaults` of every item type 1 … %d, the `Lang` key caches,
`Main.itemAnimations`, `ArmorSetBonuses.SetsContaining`, the bool sets and map-legend keys the grid catalogue reads).
Sources (sha256 prefixes): %s.
Static metadata only — numbers, flags and language keys; every displayed string is looked up in the player's own
`Terraria.exe` language at run time. Do not edit; parsed by `OriginalForestGuideCraftGridCatalog.parseData`.
Verified scope: see `catalog-production/REPORT.md`.
-/

namespace Lean4Terria.OriginalForestGuideCraftGridCatalog.Data

def packed : String := "%s"

end Lean4Terria.OriginalForestGuideCraftGridCatalog.Data
''' % (count - 1, shas, text.replace("\n", "\\n"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write(lean)
    print(len(L), "records,", len(text), "bytes ->", out)

main()
