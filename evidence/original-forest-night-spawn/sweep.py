"""Native controlled seed sweep over the unmodified seed-42 spawn terrain."""
from collections import Counter
from itertools import count, islice
from pathlib import Path
import argparse
import json
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture import (SCENARIOS, TRACKED, add_instrumentation, decode_rows, frame_after, frame_inputs, parse_world,
                     load_world, make_host, native_process, prepare_world, private_run, exclusive, sha)
from forestlib import cells2, npc_reg, regsetf, rng_capture
from craftlib import sets
from uni import UnifiedRandom


def candidate_seeds(samples):
    # With zero nearby slots/towns and one player at the default spawn,
    # native GetSpawnRate takes 600 * 0.6 * 0.6 = 216.
    matching = (seed for seed in count(1) if UnifiedRandom(seed).next(216) == 0)
    return list(islice(matching, samples)) + [1, 2, 42]


def allowed(s, near):
    s.setf("player", "nearbyActiveNPCs", "f32", near)
    s.setf("player", "townNPCs", "i32", 0)
    sets(s, "Terraria.NPC", "noSpawnCycle", "bool", False)


def capture(run, mode, samples, life_max, fireflies):
    seed, moon, time, _ = SCENARIOS[mode]
    world, world_sha = prepare_world(run, seed, moon, time)
    private = make_host(run)
    add_instrumentation(run, private, direct=True)
    s = load_world(world)
    s.setf("player", "statLifeMax", "i32", life_max)
    s.setf("player", "statLifeMax2", "i32", life_max)
    s.setf("player", "statLife", "i32", life_max)
    if fireflies:
        sets(s, "Terraria.NPC", "fireFlyChance", "i32", 1)
        sets(s, "Terraria.NPC", "fireFlyMultiple", "i32", 1)
    box = (1950, 216, 2260, 426)
    s.dump2("geometry.tiles", *box)
    shape = [
        ("tileSolid", "Terraria.Main", "tileSolid"),
        ("tileSolidTop", "Terraria.Main", "tileSolidTop"),
        ("wallHouse", "Terraria.Main", "wallHouse"),
        ("inheritBelow", "Terraria.ID.TileID+Sets", "InheritTypeOfTileBelowForNPCSpawning"),
        ("desertWalls", "Terraria.ID.WallID+Sets", "AllowsUndergroundDesertEnemiesToSpawn"),
    ]
    for label, owner, field in shape:
        s.dump_arr("geometry." + label, owner, field, "bool")
    seeds = candidate_seeds(samples)
    for k, seed in enumerate(seeds, 1):
        prefix = str(k)
        allowed(s, 6.0 if k == len(seeds) else 0.0)
        s.seed(seed)
        rng_capture(s, prefix + ".initial.")
        frame_inputs(s, prefix)
        s.callstatic("Terraria.NPC", "SpawnNPC")
        frame_after(s, prefix)
        for slot in range(2, TRACKED):
            npc_reg(s, slot)
            regsetf(s, "active", "bool", False)
        # NewNPC sets protection to two. Clear it through native countdown
        # before the next independently seeded attempt.
        s.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
        s.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
    binary, log = native_process(private, run, s.end())
    assert sha(world) == world_sha
    rows = decode_rows(s, binary, log, seeds)
    assert len(rows) == len(seeds)
    assert rows[-1]["attemptReturn"] == [0x1d, 0] and rows[-1]["phase"]["samples"] == 0
    flat = dict(s.decode(binary))
    cells = cells2(flat["geometry.tiles"], *box)
    header = parse_world(world.read_bytes())[1]
    geometry = dict(box=box, tiles=[[x, y, c["type"], c["active"], c["inActive"], c["liquid"], c["liquidType"], c["wall"]]
                                    for (x, y), c in cells.items() if c["type"] or c["active"] or c["wall"] or c["liquid"]],
                    width=header["maxTilesX"], height=header["maxTilesY"], surface=header["worldSurface"],
                    rockLayer=header["rockLayer"], spawnX=header["spawnTileX"],
                    arrays={key: flat["geometry." + key] for key, _, _ in shape})
    out = dict(scenario="sweep-" + mode, seed=SCENARIOS[mode][0], moon=moon, time=time,
               lifeMax=life_max, forcedFireflies=fireflies, frames=rows, geometry=geometry)
    exclusive(run / "native.json", json.dumps(out, separators=(",", ":")).encode())
    print(run)
    print("type coverage", sorted(Counter(b["args"][2] for r in rows if "leaf" in r for b in r["births"]).items()))
    print("selected terrain", Counter((r["inputs"]["tileType"], r["inputs"]["waterTile"]) for r in rows if "inputs" in r))
    print("attempt exits", Counter(tuple(r["attemptReturn"]) for r in rows if "attemptReturn" in r))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=SCENARIOS)
    parser.add_argument("--samples", type=int, default=400)
    parser.add_argument("--life-max", type=int, default=100)
    parser.add_argument("--fireflies", action="store_true")
    args = parser.parse_args()
    with private_run("sweep-" + args.scenario) as (run, _):
        print("capturing", run, flush=True)
        capture(run, args.scenario, args.samples, args.life_max, args.fireflies)
