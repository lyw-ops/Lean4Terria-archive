"""Let the original game turn the downedBoss3 copy into a normal post-Skeletron save.

The fixture copy of seed 42 still stores the Old Man in NPC slot 0 although `downedBoss3` is set.
In the original, his next update marks `ai[3] = 1` (AI_007 IL_0eb6) and the update after that
removes him, as happens right after a real Skeletron victory. This script loads the copy in the
private dedicated-server host, runs `UpdateWorld_NPCs` until slot 0 is inactive, and saves with
`WorldFile.SaveWorld(false, false, false)`. The saved file is copied to `post-skeletron.wld`.

With `--kill-doors X Y ...` the original also removes the listed closed doors first
(`WorldGen.KillTile(x, y, false, false, noItem: true)`), for fixtures whose production comparison
would otherwise stop at the unported Angry Bones door branch. Output: `--out NAME`.
`--spawn X Y` sets `Main.spawnTileX/Y` before the save (GUI fixture: the character enters standing on
the natural-birth tile).
"""
import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from base_probe import load_world, make_host
from capture import world_copy
from capture_opening import parse_world, snapshot
from meleelib import npc_reg
from safeio import exclusive, native_process, regular, sha
from session_capture import private_run

FRAMES = 2


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="post-skeletron.wld")
    p.add_argument("--kill-doors", nargs="*", type=int, default=[])
    p.add_argument("--spawn", nargs=2, type=int, default=None)
    args = p.parse_args()
    doors = list(zip(args.kill_doors[::2], args.kill_doors[1::2]))
    out = HERE / args.out
    if out.exists():
        raise SystemExit(f"{out} exists")
    with private_run("fixture") as run:
        world, header = world_copy(run)
        source_hash = sha(world)
        host = make_host(run)
        s = load_world(world)
        for x, y in doors:
            s.callm2(f"kill{x}", "static", "KillTile",
                     [("i32", x), ("i32", y), ("bool", False), ("bool", False), ("bool", True)],
                     static_type="Terraria.WorldGen")
        for x, y in doors:
            s.dump2(f"door{x}", x - 1, y - 1, x + 2, y + 4)
        for frame in range(FRAMES + 1):
            for slot in (0, 1):
                snapshot(s, f"{frame}.n{slot}", lambda s, slot=slot: npc_reg(s, slot), {"active": "bool", "netID": "i32"})
            if frame < FRAMES:
                s.swap("UpdateNPCs")
                s.callm("npc", "maininst", "UpdateWorld_NPCs", [])
        if args.spawn:
            s.setf("Main", "spawnTileX", "i32", args.spawn[0])
            s.setf("Main", "spawnTileY", "i32", args.spawn[1])
        s.callm2("save", "static", "SaveWorld", [("bool", False), ("bool", False), ("bool", False)],
                 static_type="Terraria.IO.WorldFile")
        binary, _ = native_process(host, run, s.end())
        flat = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in s.decode(binary)}
        slots = {k: v for k, v in flat.items() if ".n" in k}
        assert flat["0.n0.netID"] == 37 and flat["0.n0.active"], slots
        assert not flat[f"{FRAMES}.n0.active"] and flat[f"{FRAMES}.n1.active"], slots
        saved = regular(world).read_bytes()
        assert sha(world) != source_hash
        _, saved_header, _ = parse_world(saved)
        assert saved_header["downedBoss3"] and saved_header["seedText"] == "42" and saved_header["gameMode"] == 0
        if args.spawn:
            assert (saved_header["spawnTileX"], saved_header["spawnTileY"]) == tuple(args.spawn), saved_header
        from forestlib import cells2
        for x, y in doors:
            cells = cells2(flat[f"door{x}"], x - 1, y - 1, x + 2, y + 4)
            assert not any(c["active"] and c["type"] in (10, 11) for c in cells.values()), (x, y)
        exclusive(out, saved)
        exclusive(run / "fixture.json", (json.dumps(dict(slots=slots, killedDoors=doors, sourceSha256=source_hash,
                                                         savedSha256=sha(out)), indent=2) + "\n").encode())
        print("saved", out, sha(out), slots)


if __name__ == "__main__":
    main()
