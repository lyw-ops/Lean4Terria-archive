"""Original client-caller frames for `OriginalSession.State.stepClient` / `State.drawLighting`.

Host: a private physical copy of the installed 1.4.5.8 `TerrariaServer.exe` run by a private copy of the
game's own Mono launcher (the formal headless session host of `.lake/forest-desktop-integration/mechanic-hurt`).
`Main.myPlayer = 1`, single player (`netMode 0`), `Main.dedServ = true`.

Fixture (applied identically by Replay.lean, all declared in `scenarios.py`):
  * the world file is loaded by the original `WorldGen.serverLoadWorldCallBack`; a new `Player` is spawned;
  * optional player tile (position x*16-2, y*16-42, zero velocity, fallStart), long immunity;
  * declared inventory slots (`Item.SetDefaults`), one `Player.UpdateSceneMetrics` + `UpdateBiomes`
    (the Lean start state holds the same PerspectivePlayer-less scan);
  * client entry: `Lighting.Initialize()` and `Main.renderNow = true`, what `Player.Spawn`'s
    `BlackFadeCameraTeleport` leaves for the first world draw (`OriginalSession.State.enterClient`).

Every update, in `DoUpdateInWorld_Inner` order of the stages the session host runs:
  declared draw-phase leftovers are written first (they are *inputs*, the draw's UI is not run):
    PlayerInput.Triggers.Current.KeyStatus, PlayerInput.ScrollWheelDelta, Main.mouseX/Y, Main.screenPosition,
    Player.mouseInterface, Player.changeItem, Main.playerInventory, Main.mouseRight / mouseRightRelease,
    Main.mouseItem, inventory slot edits;
  NPC.UpdateProtectedSpawnSlots; Main._gameUpdateCount = 65536 + tick;
  SwapRandom("UpdatePlayers"); **Main.player[1].Update(1)** (the complete original method: UpdateBiomes,
    ResetControls, TriggersSet.CopyInto, SelectedItemState.Select, HandleHotbarControls, dropItemCheck,
    SelectedItemState.Update, ResetEffects, UpdateBuffs, ItemCheck, GrabItems, ...);
  UpdateWorld_SpawnNPCs; UpdateWorld_NPCs; UpdateWorld_Gores; UpdateWorld_Projectiles; UpdateWorld_Items;
  UpdateWorld_Time. (Dust, liquid, WorldGen.UpdateWorld and net stages are not run on this host.)
Every declared draw: `Main.ProbeDrawLighting()`, a clone of the original `Main.DoDraw` instructions
  IL_0390..03be, IL_03cc..03d1 and IL_0eac..0eb5: `renderNow` → two `Lighting.LightTiles(GetAreaToLight())`
  around `renderCount = 99`, `renderNow = false`, then the ordinary `Lighting.LightTiles(GetAreaToLight())`.
  LightTiles, LightingEngine.ProcessArea (ExportToMiniMap / Main.UpdateSceneMetrics / ProcessScan /
  ProcessBlur + Present), SceneMetrics.Scan and AddPlayerEffects are the complete original methods.
"""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import struct
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from base_probe import add_instrumentation, load_world, make_host
from capture_opening import GUC0, LOAD_SEED, parse_world, WHO, bstr, player_reg, rng_capture, scan
from craftlib import regsetf, sets
from forestlib import sf2reg, regidx, regf, regval, regstr
from meleelib import npc_reg
from safeio import RESOURCES, WORLD, checked, exclusive, native_process, regular, sha
import scenarios

KEYS = ["MouseLeft", "MouseRight", "Up", "Down", "Left", "Right", "Jump", "Inventory", "Throw",
        "HotbarPlus", "HotbarMinus"] + ["Hotbar%d" % i for i in range(1, 11)]
SLOTS = 60
PLAYER = dict(position="vec2", velocity="vec2", direction="i32", itemAnimation="i32", itemAnimationMax="i32",
              itemTime="i32", itemTimeMax="i32", reuseDelay="i32", controlUseItem="bool", releaseUseItem="bool",
              delayUseItem="bool", mouseInterface="bool", changeItem="i32", afkCounter="i32", immuneTime="i32",
              immune="bool", statLife="i32", statMana="i32", manaRegenCount="i32", dead="bool", noThrow="i32",
              releaseThrow="bool", controlThrow="bool", lastItemUseAttemptSuccess="bool", fallStart="i32",
              tileTargetX="i32", tileTargetY="i32", channel="bool", pendingItemReuse="bool", respawnTimer="i32")
SELECTION = ("selected", "hotbar", "buffered", "overridden")
ZONES = ("ZoneWaterCandle", "ZonePeaceCandle", "ZoneShadowCandle", "ZoneDungeon")
SLOT_FIELDS = {"active": "bool", "netID": "i32", "type": "i32", "position": "vec2"}
COUNTERS = ("ProcessArea", "MainUpdateSceneMetrics", "BlackFade", "Scan", "ScanTiles", "AddPlayerEffects",
            "PlayerUpdateSceneMetrics", "UpdateBiomes", "DropItemCheck", "DropSelectedItem", "ItemCheck",
            "ResetEffects", "Select", "SelectionUpdate", "SelectionChanged", "SelectSound")
STREAMS = ("UpdatePlayers", "SpawnNPC", "UpdateNPCs", "UpdateTime")

_table = rng_capture


def rng(s, label):
    _table(s, label)
    s.callm2(label + "cursor", "static", "ProbeRandomCursor", [], ret="i32", static_type="Terraria.Main")


def keys(s, pressed):
    s.b += bytes([68]) + bstr("Terraria.GameInput.PlayerInput, TerrariaServer") + bstr("Triggers")
    s.b += bytes([69]) + bstr("Current") + bytes([69]) + bstr("KeyStatus")
    for k in KEYS:
        s.callm2("ks", "reg", "set_Item", [("str", k), ("bool", k in pressed)])


def player(s, label):
    for name, kind in PLAYER.items():
        player_reg(s); regf(s, name); regval(s, f"{label}.{name}", kind)
    for name in SELECTION:
        player_reg(s); regf(s, "selectedItemState"); regf(s, name); regval(s, f"{label}.sel.{name}", "i32")
    player_reg(s); s.callm2(label + ".selectedItem", "reg", "get_selectedItem", [], ret="i32")
    player_reg(s); s.callm2(label + ".held", "reg", "get_HeldItem", [], ret="reg")
    regf(s, "type"); regval(s, label + ".heldType", "i32")
    for zone in ZONES:
        player_reg(s); s.callm2(f"{label}.{zone}", "reg", "get_" + zone, [], ret="bool")
    for i in range(44):
        s.getf_idx(f"{label}.buffType{i}", "player", "buffType", i)
        s.getf_idx(f"{label}.buffTime{i}", "player", "buffTime", i)
    s.dumpinv(label + ".inventory")
    s.mouseitem(label + ".mouseItem")
    for name, kind in (("blockMouse", "bool"), ("playerInventory", "bool"), ("renderNow", "bool"),
                       ("renderCount", "i32"), ("mapDelay", "i32")):
        s.gets(f"{label}.Main.{name}", "Terraria.Main", name, kind)


def counters(s, label):
    for name in COUNTERS:
        s.gets(f"{label}.count.{name}", "Terraria.Main", "ProbeCount" + name, "i32")


def lighting(s, label):
    sf2reg(s, "Terraria.Lighting", "_activeEngine"); regf(s, "_state"); regstr(s, label + ".engineState")
    for name, kind in (("renderNow", "bool"), ("renderCount", "i32"), ("mapDelay", "i32")):
        s.gets(f"{label}.{name}", "Terraria.Main", name, kind)
    def metrics():
        s.callm2("_m", "static", "get_SceneMetrics", [], ret="reg", static_type="Terraria.Main")
    metrics(); s.callm2("_t", "reg", "get_LastScanTime", [], ret="reg"); regstr(s, label + ".lastScanTime")
    metrics(); s.callm2("_c", "reg", "get_Center", [], ret="reg"); regval(s, label + ".center", "vec2")
    for zone in ZONES[:3]:
        metrics(); regf(s, zone); regval(s, f"{label}.{zone}", "bool")
    for name in ("WaterCandleCount", "PeaceCandleCount", "ShadowCandleCount", "DungeonTileCount"):
        metrics(); s.callm2(f"{label}.{name}", "reg", "get_" + name, [], ret="i32")
    counters(s, label)


def setf_reg_vec(s, field, x, y):
    s.b += bytes([78]) + bstr(field) + bytes([3]) + struct.pack("<ff", x, y)


@contextmanager
def private_run(phase):
    checked(HERE)
    run = Path(tempfile.mkdtemp(prefix=phase + "-", dir=HERE))
    originals = [RESOURCES / "Terraria.exe", RESOURCES / "TerrariaServer.exe", RESOURCES / "FNA.dll", WORLD]
    before = {str(p): sha(p) for p in originals}
    try:
        yield run
    finally:
        after = {str(p): sha(p) for p in originals}
        exclusive(run / "input-integrity.json", (json.dumps({"before": before, "after": after}, indent=2) + "\n").encode())
        if after != before:
            raise RuntimeError("an original source hash changed during the run")


def build(world, sc):
    s = load_world(world)
    s.setf("Main", "ignoreErrors", "bool", False)
    s.callstatic("Terraria.Lighting", "Initialize")
    s.callstatic("Terraria.Main", "ProbeInitUnloadedGoreAssets")
    if sc.get("playerTile"):
        x, y = sc["playerTile"]
        px, py = x * 16 - 2, y * 16 - 42
        s.setf("player", "position", "vec2", (px, py))
        s.setf("player", "velocity", "vec2", (0, 0))
        s.setf("player", "fallStart", "i32", py // 16)
    s.setf("player", "immune", "bool", True)
    s.setf("player", "immuneTime", "i32", sc["immuneTime"])
    for slot, item, stack in sc["inventory"]:
        s.setinv(slot, item, stack)
    if sc.get("death"):
        # Declared dead local player (root addition): KillMe's lasting fields only.
        s.setf("player", "dead", "bool", True)
        s.setf("player", "statLife", "i32", 0)
        s.setf("player", "respawnTimer", "i32", sc["death"]["respawnTimer"])
    w, h = sc["screen"]
    s.setf("Main", "screenWidth", "i32", w)
    s.setf("Main", "screenHeight", "i32", h)
    s.setf("Main", "mapEnabled", "bool", sc.get("mapEnabled", True))
    s.setf("Main", "screenPosition", "vec2", tuple(map(float, sc["ticks"][0]["camera"])))
    if sc.get("entry") == "blackFade":
        # Entry probe: the calls Player.Spawn makes for the local player once the camera jumps
        # (StartCameraTransitionForPlayerTeleport IL_005d, UpdateBiomesIfMovedEnoughForBlackFade IL_0013..001a).
        s.newinto("Terraria.SceneState", "Main", "SceneState")
        s.callstatic("Terraria.Main", "BlackFadeCameraTeleport")
        scan(s, "fixture")
        player_reg(s)
        s.callm2("fixtureBiomes", "reg", "UpdateBiomes", [])
    else:
        scan(s, "fixture")
        player_reg(s)
        s.callm2("fixtureBiomes", "reg", "UpdateBiomes", [])
        # Client entry state for the first world draw (see the module docstring).
        s.setf("Main", "renderNow", "bool", True)
    sf2reg(s, "Terraria.Main", "_gameUpdateCount"); regstr(s, "guc0")
    player(s, "start")
    lighting(s, "start.light")
    for i in range(SLOTS):
        for name, kind in SLOT_FIELDS.items():
            npc_reg(s, i); regf(s, name); regval(s, f"start.n{i}.{name}", kind)
    for stream in STREAMS:
        s.swap(stream)
        rng(s, f"start.{stream}.")
    for index, tick in enumerate(sc["ticks"], 1):
        k = str(index)
        for d in range(tick.get("drawsBefore", 0)):
            s.setf("Main", "screenPosition", "vec2", tuple(map(float, tick["camera"])))
            s.callm("draw", "maininst", "ProbeDrawLighting", [])
            lighting(s, f"{k}.pre{d}")
        # Declared leftovers of the preceding draw and of the input poll.
        keys(s, set(tick["keys"]))
        sets(s, "Terraria.GameInput.PlayerInput", "ScrollWheelDelta", "i32", tick["scrollWheelDelta"])
        s.setf("Main", "screenPosition", "vec2", tuple(map(float, tick["camera"])))
        s.setf("Main", "mouseX", "i32", tick["mouse"][0])
        s.setf("Main", "mouseY", "i32", tick["mouse"][1])
        s.setf("player", "mouseInterface", "bool", tick["mouseInterface"])
        s.setf("Main", "playerInventory", "bool", tick["inventoryOpen"])
        s.setf("Main", "mouseRight", "bool", tick.get("mouseRight", False))
        s.setf("Main", "mouseRightRelease", "bool", tick.get("mouseRightRelease", False))
        if tick["changeItem"] is not None:
            s.setf("player", "changeItem", "i32", tick["changeItem"])
        for slot, item, stack in tick["slots"]:
            s.setinv(slot, item, stack)
        if tick["cursor"] is not None:
            s.setmouse(*tick["cursor"])
        s.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
        s.b += (bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount")
                + struct.pack("<I", GUC0 + index))
        s.swap("UpdatePlayers")
        s.calli("Update", WHO)
        rng(s, k + ".UpdatePlayers.")
        player(s, k)
        counters(s, k)
        s.swap("SpawnNPCs")
        s.callm("spawn", "maininst", "UpdateWorld_SpawnNPCs", [])
        s.swap("SpawnNPC")
        rng(s, k + ".SpawnNPC.")
        s.swap("UpdateNPCs")
        s.callm("npc", "maininst", "UpdateWorld_NPCs", [])
        rng(s, k + ".UpdateNPCs.")
        for i in range(SLOTS):
            for name, kind in SLOT_FIELDS.items():
                npc_reg(s, i); regf(s, name); regval(s, f"{k}.n{i}.{name}", kind)
        s.swap("UpdateGores")
        s.callm("gores", "maininst", "UpdateWorld_Gores", [])
        s.swap("UpdateProjectiles")
        s.callm("projectiles", "maininst", "UpdateWorld_Projectiles", [])
        s.swap("UpdateItems")
        s.callm("worldItems", "maininst", "UpdateWorld_Items", [])
        s.items(k + ".items")
        s.swap("UpdateTime")
        s.callm("time", "maininst", "UpdateWorld_Time", [])
        rng(s, k + ".UpdateTime.")
        for d in range(tick["draws"]):
            s.setf("Main", "screenPosition", "vec2", tuple(map(float, tick["camera"])))
            s.callm("draw", "maininst", "ProbeDrawLighting", [])
            lighting(s, f"{k}.draw{d}")
            between = tick.get("between")
            if between and between["after"] == d:
                # What this draw's interface did after its lighting pass.
                for slot, item, stack in between["slots"]:
                    s.setinv(slot, item, stack)
                s.setmouse(*between["cursor"])
    return s


def fixture_copy(run, source):
    data = regular(source).read_bytes()
    _, header, _ = parse_world(data)
    assert header["seedText"] == "42" and header["gameMode"] == 0 and not header["hardMode"]
    destination = run / "world.wld"
    exclusive(destination, data)
    return destination


def bits(v):
    return [x & 0xffffffff for x in v] if isinstance(v, (list, tuple)) else v


def capture(run, sc):
    world = fixture_copy(run, HERE.parent.parent / sc["world"])
    world_hash = sha(world)
    host = make_host(run)
    add_instrumentation(run, host)
    s = build(world, sc)
    binary, log = native_process(host, run, s.end())
    assert sha(world) == world_hash
    flat = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in s.decode(binary)}
    assert flat["guc0"] == str(GUC0), flat["guc0"]

    def table(label):
        return dict(table=[flat[f"{label}.rng{i}"] for i in range(56)], index=flat[f"{label}.cursor"])

    def count(label):
        return {name: flat[f"{label}.count.{name}"] for name in COUNTERS}

    def player_at(label):
        out = {name: bits(flat[f"{label}.{name}"]) for name in PLAYER}
        out["selection"] = {name: flat[f"{label}.sel.{name}"] for name in SELECTION}
        out["selectedItem"] = flat[label + ".selectedItem"]
        out["heldType"] = flat[label + ".heldType"]
        out.update({zone: flat[f"{label}.{zone}"] for zone in ZONES})
        out["buffType"] = [flat[f"{label}.buffType{i}"] for i in range(44)]
        out["buffTime"] = [flat[f"{label}.buffTime{i}"] for i in range(44)]
        out["inventory"] = [list(x) for x in flat[label + ".inventory"]]
        out["mouseItem"] = list(flat[label + ".mouseItem"])
        out.update({name: flat[f"{label}.Main.{name}"] for name in ("blockMouse", "playerInventory", "renderNow", "renderCount", "mapDelay")})
        return out

    def light_at(label):
        out = {name: flat[f"{label}.{name}"] for name in ("engineState", "renderNow", "renderCount", "mapDelay")}
        out["lastScanTime"] = int(flat[label + ".lastScanTime"])
        out["center"] = bits(flat[label + ".center"])
        out.update({name: flat[f"{label}.{name}"] for name in ZONES[:3] + ("WaterCandleCount", "PeaceCandleCount", "ShadowCandleCount", "DungeonTileCount")})
        out["count"] = count(label)
        return out

    def slots(label):
        return [{name: bits(flat[f"{label}.n{i}.{name}"]) for name in SLOT_FIELDS} for i in range(SLOTS)]

    rows = []
    for index, tick in enumerate(sc["ticks"], 1):
        k = str(index)
        rows.append(dict(tick=index, input=tick, player=player_at(k), count=count(k),
                         rng={name: table(f"{k}.{name}") for name in STREAMS},
                         slots=slots(k), items=flat[k + ".items"],
                         drawsBefore=[light_at(f"{k}.pre{d}") for d in range(tick.get("drawsBefore", 0))],
                         draws=[light_at(f"{k}.draw{d}") for d in range(tick["draws"])]))
    report = dict(scenario=sc["name"], description=sc["description"], world=sc["world"], worldSha256=world_hash,
                  loadSeed=LOAD_SEED, gameUpdateCount0=GUC0, playerTile=sc.get("playerTile"),
                  immuneTime=sc["immuneTime"], inventory=sc["inventory"], screen=sc["screen"], entry=sc.get("entry"),
                  death=sc.get("death"),
                  serverSha256=sha(RESOURCES / "TerrariaServer.exe"),
                  start=dict(player=player_at("start"), light=light_at("start.light"), slots=slots("start"),
                             streams={name: table(f"start.{name}") for name in STREAMS}),
                  rows=rows)
    exclusive(run / "native.json", json.dumps(report, separators=(",", ":")).encode())
    last = rows[-1]
    print(sc["name"], "ticks", len(rows), "draws", sum(len(r["draws"]) + len(r["drawsBefore"]) for r in rows),
          "LightTiles", (last["draws"] or [dict(count=last["count"])])[-1]["count"]["ProcessArea"],
          "selects", last["count"]["Select"], "changed", last["count"]["SelectionChanged"],
          "itemCheck", last["count"]["ItemCheck"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scenario", choices=sorted(scenarios.ALL))
    args = p.parse_args()
    sc = scenarios.ALL[args.scenario]()
    with private_run("run-" + args.scenario) as run:
        print("capturing", run, flush=True)
        exclusive(run / "scenario.json", json.dumps(sc, indent=1).encode())
        capture(run, sc)
