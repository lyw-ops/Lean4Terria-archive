"""Static facts of the 1.4.5.8 runtime read back from the private host (no Lean value is derived from these at
run time; they are compared with the hand-written tables by Replay.lean's `--facts` mode).

Reads after the real world load and one real `Player.Update`: item defaults of 148 / 3117 / 5322, the tile tables
the anchor and overlap rules read (all 754 ids), the reach statics, and the player fields PlaceThing reads.
usage: facts.py
"""
import json
import sys
from candlelib import *

ITEM_FIELDS = dict(type="i32", useStyle="i32", useAnimation="i32", useTime="i32", autoReuse="bool", consumable="bool",
                   createTile="i32", createWall="i32", placeStyle="i32", tileBoost="i32", maxStack="i32", useTurn="bool",
                   holdStyle="i32", width="i32", height="i32", damage="i32", pick="i32", axe="i32", hammer="i32",
                   shoot="i32", mana="i32", tileWand="i32", reuseDelay="i32", noMelee="bool", channel="bool",
                   melee="bool", ranged="bool", potion="bool", buffType="i32", fishingPole="i32",
                   mountType="i32", healLife="i32", healMana="i32", flame="bool")
MAIN_TABLES = ("tileTable", "tileSolid", "tileSolidTop", "tileCut", "tileFrameImportant", "tileNoAttach",
               "tileLavaDeath", "tileWaterDeath", "tileNoFail", "tileContainer", "tileRope", "tileMoss")
SET_TABLES = ("Platforms", "BreakableWhenPlacing", "Torches", "IsATreeTrunk", "DoesntPlaceWithTileReplacement",
              "DoesntGetReplacedWithTileReplacement", "IsAContainer", "FrameImportantEchoCulling")
ITEMS = (148, 3117, 5322, 36, 94, 2)


def build(world):
    s = load_world(world)
    s.setf("Main", "ignoreErrors", "bool", False)
    s.callstatic("Terraria.Lighting", "Initialize")
    s.callstatic("Terraria.Main", "ProbeInitUnloadedGoreAssets")
    for slot, item in enumerate(ITEMS):
        s.setinv(slot, item, 5)
        for name, kind in ITEM_FIELDS.items():
            player_reg(s); regf(s, "inventory"); regidx(s, slot); regf(s, name); regval(s, f"item{item}.{name}", kind)
        player_reg(s); regf(s, "inventory"); regidx(s, slot)
        s.callm2(f"item{item}.IsAir", "reg", "get_IsAir", [], ret="bool")
    for table in MAIN_TABLES:
        s.dump_arr("Main." + table, "Terraria.Main", table, "bool")
    for table in SET_TABLES:
        s.dump_arr("Sets." + table, "Terraria.ID.TileID+Sets", table, "bool")
    for table in ("SkipsInitialUseSound", "PlaceTileOnAltUse", "SingleUseInGamepad", "IsAKite", "ShootsOnUseRelease"):
        s.dump_arr("ItemSets." + table, "Terraria.ID.ItemID+Sets", table, "bool")
    # One real update, nothing pressed, so ResetEffects has written the reach statics.
    s.setf("Main", "screenWidth", "i32", 1920)
    s.setf("Main", "screenHeight", "i32", 1080)
    s.swap("UpdatePlayers")
    s.calli("Update", WHO)
    for name in ("tileRangeX", "tileRangeY", "DefaultTileRangeX", "DefaultTileRangeY", "tileTargetX", "tileTargetY"):
        s.gets("Player." + name, "Terraria.Player", name, "i32")
    for name, kind in (("blockRange", "i32"), ("tileSpeed", "f32"), ("wallSpeed", "f32"), ("pickSpeed", "f32"),
                       ("noBuilding", "bool"), ("noItems", "bool"), ("gravDir", "f32"), ("width", "i32"),
                       ("height", "i32"), ("stealth", "f32"), ("pulley", "bool"), ("autoReuseGlove", "bool"),
                       ("cursorItemIconEnabled", "bool"), ("dontConsumeWand", "bool")):
        player_reg(s); regf(s, name); regval(s, "player." + name, kind)
    s.getf_idx("player.builderAccStatus10", "player", "builderAccStatus", 10)
    player_reg(s); s.callm2("player.TileReplacementEnabled", "reg", "get_TileReplacementEnabled", [], ret="bool")
    for name, kind in (("maxTilesX", "i32"), ("maxTilesY", "i32"), ("netMode", "i32"), ("dedServ", "bool"),
                       ("SmartCursorShowing", "bool"), ("blockMouse", "bool"), ("maxDustToDraw", "i32"),
                       ("gameMenu", "bool"), ("gamePaused", "bool")):
        s.gets("Main." + name, "Terraria.Main", name, kind)
    s.callm2("Main.SmartCursorIsUsed", "static", "get_SmartCursorIsUsed", [], ret="bool", static_type="Terraria.Main")
    s.callm2("PlayerInput.UsingGamepad", "static", "get_UsingGamepad", [], ret="bool",
             static_type="Terraria.GameInput.PlayerInput")
    s.callm2("SmartCursorHelper.TileTargetDesired", "static", "TileTargetDesired", [], ret="bool",
             static_type="Terraria.GameContent.SmartCursorHelper")
    return s


if __name__ == "__main__":
    with private_run("facts") as run:
        print("capturing", run, flush=True)
        world = fixture_copy(run)
        host = make_host(run)
        add_instrumentation(run, host)
        s = build(world)
        binary, log = native_process(host, run, s.end())
        flat = flatten(s.decode(binary))
        out = {}
        for key, value in flat.items():
            if isinstance(value, list) and value and isinstance(value[-1], tuple):
                out[key] = dict(length=value[-1][1], true=value[:-1])
            elif key.startswith(("item", "player.", "Player.", "Main.", "PlayerInput.", "SmartCursorHelper.")):
                out[key] = bits(value)
        out["serverSha256"] = sha(RESOURCES / "TerrariaServer.exe")
        out["worldSha256"] = sha(world)
        exclusive(run / "facts.json", (json.dumps(out, indent=0, sort_keys=True) + "\n").encode())
        for item in ITEMS:
            print(item, {k.split(".", 1)[1]: v for k, v in out.items() if k.startswith(f"item{item}.")})
        print({k: v for k, v in out.items() if k.startswith(("player.", "Player.", "Main.", "PlayerInput.", "Smart")) and not isinstance(v, dict)})
        for k, v in out.items():
            if isinstance(v, dict):
                print(k, v["length"], len(v["true"]), [i for i in (14, 18, 19, 49, 355, 372, 646, 51, 3, 28) if i in v["true"]])
