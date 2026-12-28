#!/usr/bin/env python3
"""F5-equivalent save / reopen for walls (vanilla 1.4.5.8).
S1 (native frames, same fixture as wall_place.py on work/wall_save_world.wld): natural Dirt Wall block x 2058-2062 /
   y 290-294 with a hole at (2060,292); Wood Wall placed into the hole, (2061,292) swapped to Wood Wall, then the Wooden
   Hammer removes the natural edge (2058,292) and the new wood wall (2060,292). The box walls are recorded and
   WorldFile.SaveWorld writes the copy -> work/wall_saved.wld.
S2 (fresh process): vanilla loads wall_saved.wld; the box walls (types; frames are re-rolled at load) -> compared with S1.
S3 (fresh process, after lean/SaveCheck.lean): vanilla loads work/lean_walls.wld that Lean wrote from wall_saved.wld,
   and the box walls are compared with lean's expectation work/lean_walls_expect.json.
usage: wall_save.py [--verify-lean]  -> work/wall_save.json (and work/lean_walls_verify.json)"""
import sys, json, shutil
import wall_place as wp
from wall_place import *
SW = os.path.join(HERE, "work", "wall_save_world.wld"); SAVED = os.path.join(HERE, "work", "wall_saved.wld")


def walls_of(raw):
    return {"%d,%d" % (x, y): c["wall"] for (x, y), c in sorted(cells2(raw, *BOXW).items()) if c["wall"]}


def load_and_dump(path, name):
    cp = os.path.join(HERE, "work", "verify_" + os.path.basename(path)); shutil.copyfile(path, cp)
    s = CStream(); host_base(s, cp); s.gets("wfail", "Terraria.WorldGen", "loadFailed", "bool"); s.dump2("box", *BOXW)
    res, _ = run_named(name, s); r = dict(res)
    return dict(loadFailed=r["wfail"], walls=walls_of(r["box"]))


def main():
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), SW); os.chmod(SW, 0o644)
    for ext in (".bak", ".bak2"):
        if os.path.exists(SW + ext): os.remove(SW + ext)
    f = Session([(0, 93, 50), (1, 2746, 1)], 2057, 296, BOXW, "wall_save", chests=True,
                pre=wall_fixture(rect(2058, 290, 2062, 294, DIRTW, hole={(2060, 292)})), world=SW)
    for _ in range(10): f.tick("settle")
    phases = [ph("select", 1, {"Hotbar1"}), ph("idle", 3), ph("place", 10, {"MouseLeft"}, (2060, 292)), ph("place", 10, {"MouseLeft"}, (2061, 292)),
              ph("select_hammer", 1, {"Hotbar2"}), ph("idle", 3), ph("hammer", 24, {"MouseLeft"}, (2058, 292)), ph("idle", 34),
              ph("hammer", 24, {"MouseLeft"}, (2060, 292)), ph("idle", 34)]
    for label, n, keys, mouse, ui in phases:
        for _ in range(n): f.tick(label, keys, mouse, inventory_ui=ui)
    f.s.dump2("final", *BOXW)
    save_world(f.s)
    box0, ticks = f.run(); r = dict(f.res)
    shutil.copyfile(SW, SAVED)
    before = walls_of(r["final"])
    reload = load_and_dump(SAVED, "wall_save_reload")
    out = dict(doc=__doc__, in_memory_before_save=before, reloaded=reload, same=(not reload["loadFailed"]) and reload["walls"] == before)
    json.dump(out, open("work/wall_save.json", "w"), indent=1)
    print("vanilla save/reopen walls:", "OK" if out["same"] else "DIFFERENT", len(before), "walls in box")


def verify_lean():
    exp = json.load(open("work/lean_walls_expect.json"))
    got = load_and_dump(os.path.join(HERE, "work", "lean_walls.wld"), "lean_walls_reload")
    ok = (not got["loadFailed"]) and got["walls"] == exp["walls"]
    json.dump(dict(expected=exp, reloaded=got, ok=ok), open("work/lean_walls_verify.json", "w"), indent=1)
    print("vanilla reload of the Lean-written world:", "OK" if ok else "DIFFERENT", len(got["walls"]), "walls in box")


if __name__ == "__main__":
    if "--verify-lean" in sys.argv: verify_lean()
    else: main()
