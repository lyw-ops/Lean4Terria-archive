"""Original seed-42 dungeon frames in the order of the production `OriginalSession.State.step`.

Fixture (applied identically by ProductionReplay.lean):
  * `post-skeletron.wld`: the fixture world with `downedBoss3` set, loaded and saved once by the original
    after the Old Man retired (make_fixture.py), i.e. an ordinary post-Skeletron save;
  * the single local player stands at the listed dungeon tile: position (x*16-2, y*16-42), velocity 0,
    fallStart = (int)(position.Y / 16), and is immune for the whole run (immuneTime 1,000,000), so NPC
    contact never calls Player.Hurt (no CombatText font on the dedicated host, no death/respawn camera);
  * the scene scan and biome update run once after the move, as the desktop black-fade spawn does;
  * no input: nothing is held or used.
Per frame: UpdateProtectedSpawnSlots, Player.Update (UpdatePlayers stream), UpdateWorld_SpawnNPCs,
UpdateWorld_NPCs, UpdateWorld_Projectiles, UpdateWorld_Time, then the scene scan. Liquid, item, dust,
gore, world-gen and network phases are not run on the host.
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
from base_probe import PLAYER, add_instrumentation, load_world, make_host, object_at, parse_log
from capture import world_copy, spawn_events
from capture_opening import CLOCK, GUC0, LOAD_SEED, parse_world, WHO, bstr, clock, draws_between, player_reg, rng_capture, scan, snapshot
from forestlib import cells2
from meleelib import npc_reg, spawn_npc
from craftlib import regsetf
from forestlib import sf2reg, regidx, regf, regval
from safeio import RESOURCES, WORLD, checked, exclusive, native_process, regular, sha

_capture_table = rng_capture
def rng_capture(s, label):
    _capture_table(s, label)
    s.callm2(label + "cursor", "static", "ProbeRandomCursor", [], ret="i32", static_type="Terraria.Main")

IMMUNE = 1_000_000
SLOTS = 60
SESSION_PLAYER = dict(PLAYER, afkCounter="i32", immuneTime="i32", immune="bool", statLife="i32",
                      fallStart="i32", nearbyActiveNPCs="f32",statMana="i32",statManaMax="i32",
                      statManaMax2="i32",manaRegen="i32",manaRegenCount="i32",manaHeat="f32",
                      latestManaPotionDamageBonus="f32",latestManaPotionDuration="f32")
SLOT_FIELDS = {"active": "bool", "netID": "i32", "type": "i32", "friendly": "bool", "damage": "i32",
               "position": "vec2", "width": "i32", "height": "i32"}
GORE_FIELDS = dict(type="i32",position="vec2",velocity="vec2",active="bool",sticky="bool",
                   alpha="i32",timeLeft="i32",rotation="f32",scale="f32",behindTiles="bool",frameCounter="u8",light="f32")

def gores(s, tag):
    for slot in range(10):
        for name,kind in GORE_FIELDS.items():
            sf2reg(s,"Terraria.Main","gore");regidx(s,slot);regf(s,name);regval(s,f"{tag}.g{slot}.{name}",kind)


@contextmanager
def private_run(phase):
    checked(HERE)
    run = Path(tempfile.mkdtemp(prefix=phase + "-", dir=HERE))
    originals = [RESOURCES / "Terraria.exe", RESOURCES / "TerrariaServer.exe", WORLD]
    before = {str(p): sha(p) for p in originals}
    try:
        yield run
    finally:
        after = {str(p): sha(p) for p in originals}
        exclusive(run / "input-integrity.json", (json.dumps({"before": before, "after": after}, indent=2) + "\n").encode())
        if after != before:
            raise RuntimeError("an original source hash changed during the run")


def build(world, args, box):
    s = load_world(world)
    if args.gores:
        s.setf("Main","ignoreErrors","bool",False)
        s.callstatic("Terraria.Lighting","Initialize")
        s.callstatic("Terraria.Main","ProbeInitUnloadedGoreAssets")
        # Observe native asset state. This headless fixture never draws.
        for typ in (151,152,153):
            sf2reg(s,"Terraria.GameContent.TextureAssets","Gore");regidx(s,typ)
            s.callm2(f"goreLoaded{typ}","reg","get_IsLoaded",[],ret="bool")
    x, y = args.player
    px, py = x * 16 - 2, y * 16 - 42
    s.setf("player", "position", "vec2", (px, py))
    s.setf("player", "velocity", "vec2", (0, 0))
    s.setf("player", "fallStart", "i32", py // 16)
    s.setf("player", "immune", "bool", True)
    s.setf("player", "immuneTime", "i32", IMMUNE)
    scan(s, "dungeon")
    s.callm2("initialDungeonTiles", "reg", "get_DungeonTileCount", [], ret="i32")
    player_reg(s)
    s.callm2("dungeonBiomes", "reg", "UpdateBiomes", [])
    player_reg(s)
    s.callm2("initialZoneDungeon", "reg", "get_ZoneDungeon", [], ret="bool")
    snapshot(s, "start.player", player_reg, SESSION_PLAYER)
    if args.scripted_door:
        dx, dy = args.scripted_door
        s.swap("probeSpawn")
        spawn_npc(s, "doorBones", (dx-1)*16+8, dy*16, 31)
    if args.scripted_death:
        ax, ay = args.scripted_death
        s.swap("probeSpawn")
        spawn_npc(s, "scriptedMechanic", ax * 16 + 8, ay * 16, 123)
        spawn_npc(s, "scriptedBones", ax * 16 + 14, ay * 16, 31)
        npc_reg(s, 1)
        regsetf(s, "life", "i32", 5)
    for i in range(SLOTS):
        snapshot(s, f"start.n{i}", lambda s, i=i: npc_reg(s, i), SLOT_FIELDS)
    s.dump2("tiles", *box)
    s.dump_arr("tileSolid", "Terraria.Main", "tileSolid", "bool")
    s.dump_arr("tileSolidTop", "Terraria.Main", "tileSolidTop", "bool")
    s.dump_arr("platforms", "Terraria.ID.TileID+Sets", "Platforms", "bool")
    for stream in ("SpawnNPC", "UpdateNPCs", "UpdateTime", "UpdatePlayers"):
        s.swap(stream)
        rng_capture(s, f"start.{stream}.")
    for frame in range(1, args.frames + 1):
        k = str(frame)
        s.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
        s.b += (bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount")
                + struct.pack("<I", GUC0 + frame))
        s.swap("UpdatePlayers")
        s.calli("Update", WHO)
        rng_capture(s, k + ".playerRng.")
        snapshot(s, k + ".player", player_reg, SESSION_PLAYER)
        for i in range(44):
            s.getf_idx(k+f".buffType{i}","player","buffType",i)
            s.getf_idx(k+f".buffTime{i}","player","buffTime",i)
        s.swap("SpawnNPCs")
        s.callm("spawn", "maininst", "UpdateWorld_SpawnNPCs", [])
        s.swap("SpawnNPC")
        rng_capture(s, k + ".spawn.")
        clock(s, k + ".clock")
        s.swap("UpdateNPCs")
        rng_capture(s, k + ".phaseBefore.")
        for i in range(SLOTS):
            snapshot(s, f"{k}.b{i}", lambda s, i=i: npc_reg(s, i), SLOT_FIELDS)
        s.callm("npc", "maininst", "UpdateWorld_NPCs", [])
        rng_capture(s, k + ".phaseAfter.")
        for i in range(SLOTS):
            snapshot(s, f"{k}.n{i}", lambda s, i=i: npc_reg(s, i), SLOT_FIELDS)
        if args.scripted_death and not args.gores:
            s.items(k + ".items")
        if args.gores:
            s.swap("UpdateGores")
            s.callm("gores","maininst","UpdateWorld_Gores",[])
            gores(s,k)
        s.swap("UpdateProjectiles")
        s.callm("projectiles", "maininst", "UpdateWorld_Projectiles", [])
        if args.gores:
            # Longer death replays must also move drops before the next
            # Player.Update pickup; the older four-tick fixture omitted items.
            s.swap("UpdateItems")
            s.callm("worldItems","maininst","UpdateWorld_Items",[])
            s.items(k + ".items")
        s.swap("UpdateTime")
        s.callm("time", "maininst", "UpdateWorld_Time", [])
        rng_capture(s, k + ".time.")
        scan(s, k)
    s.dump2("finalTiles", *box)
    return s


def fixture_copy(run, source):
    data = regular(source).read_bytes()
    _, header, _ = parse_world(data)
    assert header["downedBoss3"] and header["seedText"] == "42" and header["gameMode"] == 0 and not header["hardMode"]
    destination = run / "dungeon.wld"
    exclusive(destination, data)
    return destination, header


def capture(run, args):
    world, header = fixture_copy(run, Path(args.world)) if args.world else world_copy(run)
    world_hash = sha(world)
    host = make_host(run)
    add_instrumentation(run, host)
    x, y = args.player
    box = (x - 155, y - 107, x + 155, y + 135)
    s = build(world, args, box)
    binary, log = native_process(host, run, s.end())
    assert sha(world) == world_hash
    flat = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in s.decode(binary)}
    spawns, attempts, births = spawn_events(log, True)
    ticks = parse_log(log)
    assert len(ticks) == args.frames

    def table(label):
        return dict(table=[flat[f"{label}.rng{i}"] for i in range(56)], index=flat[f"{label}.cursor"])

    def slots(prefix, mark="n"):
        return [object_at(flat, f"{prefix}.{mark}{i}", SLOT_FIELDS) for i in range(SLOTS)]

    rows = []
    for frame, records in enumerate(ticks, 1):
        k = str(frame)
        rows.append(dict(tick=frame, player=dict(object_at(flat, k + ".player", SESSION_PLAYER),
                             buffType=[flat[k+f".buffType{i}"] for i in range(44)],buffTime=[flat[k+f".buffTime{i}"] for i in range(44)]),
                         clock=object_at(flat, k + ".clock", CLOCK), spawnRng=table(k + ".spawn"),
                         phaseBefore=table(k + ".phaseBefore"), phaseAfter=table(k + ".phaseAfter"),
                         timeRng=table(k + ".time"), playerRng=table(k + ".playerRng"), spawns=spawns.get(frame, []), slotsBefore=slots(k, "b"),
                         slots=slots(k), npcs=records, items=flat.get(k + ".items"),
                         gores=([dict(slot=slot,**object_at(flat,f"{k}.g{slot}",GORE_FIELDS)) for slot in range(10)] if args.gores else None)))
    tiles = [[x, y, c["type"], c["half"], c["inActive"], c["slope"], c["liquid"], c["liquidType"],
              c["frameX"], c["frameY"], c["active"], c["wall"], c["color"]]
             for (x, y), c in cells2(flat["tiles"], *box).items() if c["active"] or c["wall"] or c["liquid"]]
    # Observe, without editing, the original final terrain around initially closed doors.
    initial = cells2(flat["tiles"], *box)
    final = cells2(flat["finalTiles"], *box)
    door_cells = {(x+dx,y+dy) for (x,y),c in initial.items() if c["active"] and c["type"] == 10
                  for dx in (-1,0,1) for dy in (-1,0,1)}
    final_doors = [[x,y,c["type"],c["half"],c["inActive"],c["slope"],c["liquid"],c["liquidType"],
                    c["frameX"],c["frameY"],c["active"],c["wall"],c["color"]]
                   for (x,y),c in sorted(final.items()) if (x,y) in door_cells]
    report = dict(scenario="session", world=Path(args.world).name if args.world else "downedBoss3 copy", seed=42, loadSeed=LOAD_SEED, playerTile=args.player, immuneTime=IMMUNE,
                  worldSha256=world_hash, frames=args.frames, gores=args.gores,
                  goreLoaded=([typ for typ in (151,152,153) if flat[f"goreLoaded{typ}"]] if args.gores else []),
                  initialZoneDungeon=flat["initialZoneDungeon"],
                  initialDungeonTiles=flat["initialDungeonTiles"],
                  scriptedDoor=(dict(x=(args.scripted_door[0]-1)*16+8,y=args.scripted_door[1]*16,slot=flat["doorBones"]) if args.scripted_door else None),
                  scripted=(dict(x=args.scripted_death[0]*16+8, y=args.scripted_death[1]*16,
                                 slot=flat["scriptedMechanic"], life=5, bonesSlot=flat["scriptedBones"])
                            if args.scripted_death else None),
                  start=dict(player=object_at(flat, "start.player", SESSION_PLAYER), slots=slots("start"),
                             streams={n: table(f"start.{n}") for n in ("SpawnNPC", "UpdateNPCs", "UpdateTime", "UpdatePlayers")}),
                  spawnAttempts=attempts, spawned=spawns, rows=rows, finalDoorCells=final_doors,
                  geometry=dict(box=box, tiles=tiles, width=header["maxTilesX"], height=header["maxTilesY"],
                                surface=header["worldSurface"], rock=header["rockLayer"],
                                tileSolid=flat["tileSolid"], tileSolidTop=flat["tileSolidTop"], platforms=flat["platforms"]))
    exclusive(run / "native.json", json.dumps(report, separators=(",", ":")).encode())
    print("dungeon", report["initialZoneDungeon"], report["initialDungeonTiles"], "spawns",
          sorted((t, e["netId"], e["slot"]) for t, v in spawns.items() for e in v),
          "mechanic updates", sum(len(r["npcs"]) for r in rows),
          "life", sorted({r["npcs"][0]["after"]["life"] for r in rows if r["npcs"]})[:8])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--player", nargs=2, type=int, default=(3246, 566))
    p.add_argument("--frames", type=int, default=1200)
    p.add_argument("--scripted-death", nargs=2, type=int, default=None)
    p.add_argument("--gores", action="store_true")
    p.add_argument("--scripted-door", nargs=2, type=int, default=None)
    p.add_argument("--world", default=str(HERE / "post-skeletron.wld"),
                   help="fixture world (default: the original-saved post-Skeletron copy); '' for the raw downedBoss3 copy")
    args = p.parse_args()
    with private_run(f"session-{args.player[0]}-{args.player[1]}") as run:
        print("capturing", run, flush=True)
        capture(run, args)
