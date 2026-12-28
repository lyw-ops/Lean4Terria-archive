#!/usr/bin/env python3
"""Capture local Classic contact deaths and selected gravestone landings."""
import argparse
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
native = root.parent / "original-starter-melee/1.4.5.8/native"
sys.path[:0] = [str(native), str(native / "tools")]

import plrlib
from framelib import cells2
from melee_capture import CStream, FLOOR, PX, PY, STAND, arena, collect_rng, draws_between, setup_native
from meleelib import player_reg, regf, regidx, regstr, regval, sf2reg, spawn_npc, unpack
from voidlib import wi_reg

spec = importlib.util.spec_from_file_location("player_rng_trace", root.parent / "original-player-rng/trace.py")
trace = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trace)
trace.root = root

PLAYER = dict(position="vec2", velocity="vec2", direction="i32", statLife="i32", dead="bool",
              respawnTimer="i32", numberOfDeathsPVE="i32", headVelocity="vec2",
              bodyVelocity="vec2", legVelocity="vec2", lastDeathPostion="vec2")
PROJECTILE = dict(active="bool", type="i32", position="vec2", velocity="vec2", direction="i32",
                  width="i32", height="i32", rotation="f32", aiStyle="i32", owner="i32",
                  damage="i32", knockBack="f32", timeLeft="i32", tileCollide="bool",
                  correctSlopeCollision="bool", wet="bool")
ITEM = dict(position="vec2", velocity="vec2", width="i32", height="i32",
            grabDelayTime="i32", timeSinceItemSpawned="i32")
BOX = (2037, 291, 2077, 296)
VISIBILITY = {"gameMenu": "bool", "gamePaused": "bool", "netMode": "i32", "dedServ": "bool",
              "screenWidth": "i32", "screenHeight": "i32", "maxDustToDraw": "i32"}

CASES = {
    "empty_right": (42, 1, 1, (0.0, 0.0), []),
    "empty_right_reversed": (42, 1, -1, (2.75, -1.25), []),
    "empty_left": (42, -1, -1, (0.0, 0.0), []),
    "empty_left_reversed": (42, -1, 1, (-2.75, 1.25), []),
    "one_copper": (42, 1, -1, (2.75, 1.25), [(50, 71, 1)]),
    "mixed_small": (42, -1, 1, (2.75, -1.25), [(50, 71, 9), (51, 72, 3), (52, 73, 1)]),
    "nine_gold": (42, 1, 1, (-1.5, -1.0), [(52, 73, 9)]),
    "ten_gold": (42, 1, 1, (-1.5, -1.0), [(52, 73, 10)]),
    "ten_gold_one_copper": (42, 1, 1, (-1.5, -1.0), [(50, 71, 1), (52, 73, 10)]),
    "eleven_gold": (42, -1, 1, (2.5, 1.75), [(52, 73, 11)]),
    "platinum": (42, -1, -1, (0.0, 0.0), [(53, 74, 1)]),
}
# For this matrix the previous shared fixture already established the no-coin seed-42 path.
# Other seeds exercise both sides of the velocity retry and more gravestone variants.
CASES.update({f"seed_{seed}_{coins}": (seed, 1, 1, (0.0, 0.0),
    [(52, 73, 11)] if coins == "gold" else []) for seed in (0, 1, 4, 17, 81) for coins in ("empty", "gold")})


def proj_reg(s):
    sf2reg(s, "Terraria.Main", "projectile")
    regidx(s, 0)


def fields(s, tag, register, schema):
    for name, kind in schema.items():
        register(s)
        regf(s, name)
        regval(s, f"{tag}.{name}", kind)


def result_fields(raw, tag, schema):
    return {name: unpack(kind, raw[f"{tag}.{name}"]) for name, kind in schema.items()}


def dust_pool(s, tag):
    for index in range(110):
        def dust_at(stream):
            sf2reg(stream, "Terraria.Main", "dust")
            regidx(stream, index)
        fields(s, f"{tag}.{index}", dust_at, {"active": "bool", "type": "i32"})


def setup_case(seed, side, facing, velocity, coins, air, layout, language, visible, offscreen):
    s = CStream()
    world = root / "arena.wld"
    if not world.exists():
        shutil.copyfile(native / "source/seed42_small.wld", world)
    setup_native(s, [(0, 24, 1), *coins], STAND, FLOOR, str(world))
    if language:
        # Force an actual culture change; SetLanguage returns early on an equal culture.
        for legacy_id in (2, {"en-US": 1, "zh-Hans": 7}[language]):
            s.callm2(f"language{legacy_id}", "sfield", "SetLanguage", [("i32", legacy_id)],
                     static_type="Terraria.Localization.LanguageManager", static_field="Instance")
    arena(s)
    if layout == "wall":
        for y in range(278, FLOOR):
            s.tile(dict(x=2055, y=y, type=1))
    elif layout == "short-anchor":
        for x in range(2036, 2079):
            s.tile(dict(x=x, y=FLOOR, type=0, active=x == 2057))
    s.clear_items()
    player_reg(s)
    s.setstr("player", "name", "Death Probe")
    s.setf("player", "immune", "bool", False)
    s.setf("player", "immuneTime", "i32", 0)
    s.setf("player", "statLife", "i32", 4)
    s.setf("player", "direction", "i32", facing)
    s.setf("player", "velocity", "vec2", velocity)
    if air:
        s.setf("player", "position", "vec2", (PX, PY - air))
        s.setf("player", "oldPosition", "vec2", (PX, PY - air))
        s.setf("player", "fallStart", "i32", int((PY - air) / 16))
    screen = (PX - 640, PY - air - 360) if visible else (0.0, 0.0)
    s.setf("Main", "screenPosition", "vec2", screen)
    if visible or offscreen:
        s.setf("Main", "gameMenu", "bool", False)
        s.setf("Main", "gamePaused", "bool", False)
        s.setf("Main", "screenWidth", "i32", 1280)
        s.setf("Main", "screenHeight", "i32", 720)
        s.setf("Main", "maxDustToDraw", "i32", 6000)
        dust_pool(s, "dustBefore")
    if language:
        for name, kind in VISIBILITY.items():
            s.getf(f"visibility.{name}", "Main", name, kind)
        s.callm2("deathTextCount", "sfield", "GetCategorySize", [("str", "DeathTextGeneric")], ret="i32",
                 static_type="Terraria.Localization.LanguageManager", static_field="Instance")
    spawn_npc(s, "spawnNPC", int(PX + 10 + side * 12), FLOOR * 16 - air, -3)
    s.swap("UpdatePlayers")
    s.seed(seed)
    s.rng_state("before")
    fields(s, "before", player_reg, PLAYER)
    s.keys(set())
    s.calli("Update", 1)
    s.rng_state("after")
    if visible or offscreen:
        dust_pool(s, "dustAfter")
    fields(s, "after", player_reg, PLAYER)
    fields(s, "spawn", proj_reg, PROJECTILE)
    player_reg(s)
    regf(s, "lostCoins")
    regstr(s, "lostCoins")
    proj_reg(s)
    regf(s, "miscText")
    regstr(s, "spawnText")
    s.items("coinDrops")
    s.dumpinv("inventoryAfter")
    for slot in range(len(coins)):
        fields(s, f"coins{slot}", lambda stream: wi_reg(stream, slot), ITEM)
    return s


def add_flight(s, frames, break_cell):
    for i in range(frames):
        s.swap("UpdateProjectiles")
        s.callm("projectiles", "maininst", "UpdateWorld_Projectiles", [])
        fields(s, f"flight{i+1}", proj_reg, PROJECTILE)
    s.dump2("landedTiles", *BOX)
    if break_cell is not None:
        x, y = break_cell
        s.callm2("signIndex", "static", "ReadSign", [("i32", x), ("i32", y), ("bool", False)],
                 ret="i32", static_type="Terraria.Sign")
        def first_sign(stream):
            sf2reg(stream, "Terraria.Main", "sign")
            regidx(stream, 0)
        fields(s, "sign", first_sign, {"x": "i32", "y": "i32"})
        first_sign(s)
        regf(s, "text")
        regstr(s, "landedText")
        s.clear_items()
        s.swap("UpdatePlayers")
        s.callm2("pickGrave", "static", "KillTile",
                 [("i32", x), ("i32", y), ("bool", False), ("bool", False), ("bool", False)],
                 static_type="Terraria.WorldGen")
        s.items("recovered")
        s.dump2("afterBreakTiles", x - 2, y - 2, x + 2, y + 2)


def capture(host, name, frames, break_cell=None, air=0, layout="flat", language=None,
            visible=False, offscreen=False):
    seed, side, facing, velocity, coins = CASES[name]
    s = setup_case(seed, side, facing, velocity, coins, air, layout, language, visible, offscreen)
    if frames:
        add_flight(s, frames, break_cell)
    tag = name + (f"-air{air}" if air else "") + (f"-{layout}" if layout != "flat" else "")
    if language:
        tag += f"-{language}"
    if visible:
        tag += "-visible"
    if offscreen:
        tag += "-offscreen"
    tag += ("-flight" if frames else "") + ("-break" if break_cell else "")
    (root / (tag + ".save/Players")).mkdir(parents=True, exist_ok=True)
    data, log, ok = plrlib.run_host(str(host), plrlib.OSX, str(root), tag, s.end(), check=False)
    (root / (tag + ".trace.txt")).write_text(log)
    if not ok:
        raise RuntimeError(log[-4000:])
    decoded = s.decode(data)
    raw = dict(decoded)
    before_rng, after_rng = collect_rng(decoded)
    draws, _ = draws_between(0, before_rng, after_rng)
    result = dict(name=name, layout=layout, language=language, visible=visible,
                  seed=seed, npcSide=side, inputCoins=coins,
                  before=result_fields(raw, "before", PLAYER), after=result_fields(raw, "after", PLAYER),
                  projectile=result_fields(raw, "spawn", PROJECTILE), draws=draws,
                  beforeRng=before_rng, afterRng=after_rng, lostCoins=int(raw["lostCoins"]["ret"]),
                  drops=[dict(drop, **result_fields(raw, f"coins{drop['slot']}", ITEM)) for drop in raw["coinDrops"]],
                  remainingCoins=[row for row in raw["inventoryAfter"] if 71 <= row[0] <= 74],
                  spawnText=raw["spawnText"]["ret"])
    assert result["after"]["dead"] and result["projectile"]["active"], result
    events = re.split(r"(?m)^  at Terraria\.Utilities\.UnifiedRandom\.InternalSample .*?$", log)[1:]
    player_events = [x for x in events if " at Terraria.Player.Update (System.Int32" in x]
    result["calls"] = [[name for name in re.findall(r"(?m)^  at Terraria\.([^ (]+)", e)
                        if not name.startswith("Utilities.UnifiedRandom.")] for e in player_events]
    assert len(result["calls"]) == draws
    if language:
        result["deathTextCount"] = raw["deathTextCount"]["ret"]
        result["viewport"] = {name: raw[f"visibility.{name}"] for name in VISIBILITY}
    if visible or offscreen:
        for tag_phase in ("dustBefore", "dustAfter"):
            result[tag_phase] = [unpack("i32", raw[f"{tag_phase}.{index}.type"]) for index in range(110)
                                 if unpack("bool", raw[f"{tag_phase}.{index}.active"])]
    if frames:
        result["flight"] = [result_fields(raw, f"flight{i+1}", PROJECTILE) for i in range(frames)]
        result["tiles"] = [[x, y, c["frameX"], c["frameY"]] for (x, y), c in
                           cells2(raw["landedTiles"], *BOX).items() if c["active"] and c["type"] == 85]
        if break_cell is not None:
            result["signIndex"] = raw["signIndex"]["ret"]
            assert result["signIndex"] == 0
            result["signOrigin"] = [unpack("i32", raw[f"sign.{field}"]) for field in ("x", "y")]
            result["landedText"] = raw["landedText"]["ret"]
            assert result["landedText"] == result["spawnText"]
            result["recovered"] = raw["recovered"]
            x, y = break_cell
            result["tilesAfterBreak"] = [[cx, cy] for (cx, cy), c in
                                         cells2(raw["afterBreakTiles"], x-2, y-2, x+2, y+2).items()
                                         if c["active"] and c["type"] == 85]
    (root / (tag + ".json")).write_text(json.dumps(result, ensure_ascii=False))
    print(name, "draws", draws, "kind", result["projectile"]["type"], "velocity", result["projectile"]["velocity"],
          "lost", result["lostCoins"], "coins", [(i["type"], i["stack"]) for i in result["drops"]],
          "landed", result.get("tiles", []), "recovered", result.get("recovered", []), flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", nargs="*")
    parser.add_argument("--flight", type=int, default=0)
    parser.add_argument("--break-graves", action="store_true")
    parser.add_argument("--air", type=int, default=0)
    parser.add_argument("--layout", choices=("flat", "wall", "short-anchor"), default="flat")
    parser.add_argument("--language", choices=("en-US", "zh-Hans"))
    viewport = parser.add_mutually_exclusive_group()
    viewport.add_argument("--visible", action="store_true")
    viewport.add_argument("--offscreen", action="store_true")
    args = parser.parse_args()
    if args.break_graves and args.flight == 0:
        parser.error("--break-graves requires --flight")
    host = trace.trace_host()
    cases = []
    for name in args.cases or CASES:
        result = capture(host, name, args.flight, air=args.air, layout=args.layout, language=args.language,
                         visible=args.visible, offscreen=args.offscreen)
        if args.break_graves:
            assert result["tiles"], result
            result = capture(host, name, args.flight, tuple(result["tiles"][0][:2]), air=args.air,
                             layout=args.layout, language=args.language, visible=args.visible, offscreen=args.offscreen)
        cases.append(result)
    if (not args.flight and not args.cases and not args.air and args.layout == "flat" and
            not args.language and not args.visible and not args.offscreen):
        (root / "matrix.json").write_text(json.dumps(cases, ensure_ascii=False))
