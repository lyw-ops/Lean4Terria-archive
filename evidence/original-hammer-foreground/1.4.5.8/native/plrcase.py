"""Fresh Classic test character through vanilla 1.4.5.8 code paths (no UI):
 create : new Player(); name; difficulty 0; inventory[0..2] = 3507/3509/3506 each SetDefaults then Prefix(-1)
          (UICharacterCreation.SetupPlayerStatsAndInventoryBasedOnDifficulty, Classic branch); new SavedPlayerDataWithAnnoyingRules;
          CreativePowerManager.Instance.ResetDataForNewPlayer(p); PlayerFileData.CreateAndSave(p)  (FinishCreatingCharacter)
          then a second character with the same name -> CreateAndSave picks a new file name
 stacks : Player.GetFileData(copy of v1) -> inventory[3..5] = dirt 2 x50, stone 3 x30, copper ore 12 x15 -> Player.SavePlayer(file, true, false)
 world  : seed42 world loaded -> Player.GetFileData(copy of v2) -> ChangeSpawn(2102, 306) -> SavePlayer
 reload : fresh process, Player.GetFileData(path, false) for each saved file
Main.rand is seeded (SEEDRAND) before the prefix rolls so the sample is reproducible; the UI uses whatever Main.rand state the menu left."""
import sys, os, json, shutil, glob
from plrlib import *
NAME = "LeanProbe"
SEED = 1
WORLD_SRC = os.path.join(HERE, "..", "save", "source", "seed42_small.wld")

def find_saved(run, fname):
    p = os.path.join(HERE, run + ".save", "Players", fname)
    return p if os.path.exists(p) else None

def create():
    s = PlrStream(); host_base(s)
    s.gets("PlayerPath", "Terraria.Main", "PlayerPath", "str") if False else None
    s.seed(SEED)
    for k, (tag) in enumerate(("first", "samename")):
        s.new_player(); s.setstr("player", "name", NAME); s.setf("player", "difficulty", "u8", 0)
        for slot, item in ((0, 3507), (1, 3509), (2, 3506)):
            s.setinv(slot, item, 1); s.invprefix("%s.prefixRolled%d" % (tag, slot), slot, -1)
        s.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player", "savedPerPlayerFieldsThatArentInThePlayerClass")
        s.callm2("%s.reset" % tag, "sfield", "ResetDataForNewPlayer", [("player", None)], static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
        s.callm2("%s.create" % tag, "static", "CreateAndSave", [("player", None)], ret="reg", static_type="Terraria.IO.PlayerFileData")
        s.callm2("%s.path" % tag, "reg", "get_Path", [], ret="str")
        snap_player(s, tag)
    res, log = run_named("plr_create", s)
    return collect(res)

def modify(case, src, dst, world=None, inv=(), spawn=None):
    shutil.copyfile(src, dst)
    for ext in (".bak",):
        if os.path.exists(dst + ext): os.remove(dst + ext)
    s = PlrStream(); host_base(s, world)
    s.callm2("m.getfile", "static", "GetFileData", [("str", dst), ("bool", False)], ret="reg", static_type="Terraria.Player")
    s.callm2("m.getplayer", "reg", "get_Player", [], ret="player")
    snap_player(s, "before")
    for slot, item, n in inv: s.setinv(slot, item, n)
    if spawn: s.callm2("m.spawn", "player", "ChangeSpawn", [("i32", spawn[0]), ("i32", spawn[1])])
    s.callm2("m.save", "static", "SavePlayer", [("reg", None), ("bool", True), ("bool", False)], static_type="Terraria.Player")
    snap_player(s, "after")
    res, log = run_named("plr_" + case, s)
    return collect(res)

def reload(case, path):
    before = sha(path)
    s = PlrStream(); host_base(s)
    s.callm2("r.getfile", "static", "GetFileData", [("str", path), ("bool", False)], ret="reg", static_type="Terraria.Player")
    s.callm2("r.getplayer", "reg", "get_Player", [], ret="player")
    snap_player(s, "reloaded")
    res, log = run_named("plr_reload_" + case, s)
    assert sha(path) == before, "reload changed the file"
    return collect(res)

if __name__ == "__main__":
    for d in glob.glob(os.path.join(HERE, "plr_*.save")): shutil.rmtree(d)
    out = {}
    out["create"] = c = create()
    p1 = find_saved("plr_create", NAME + ".plr"); p2 = find_saved("plr_create", NAME + "2.plr")
    print("created:", c["first"]["path"]["ret"] if isinstance(c["first"].get("path"), dict) else c["first"].get("path"), "| same-name ->", c["samename"].get("path"))
    shutil.copyfile(p1, os.path.join(WORK, "v1_starter.plr")); shutil.copyfile(p2, os.path.join(WORK, "v1_samename.plr"))
    out["stacks"] = modify("stacks", os.path.join(WORK, "v1_starter.plr"), os.path.join(WORK, "v2_stacks.plr"), inv=[(3, 2, 50), (4, 3, 30), (5, 12, 15)])
    wcopy = os.path.join(WORK, "seed42_for_plr.wld"); shutil.copyfile(WORLD_SRC, wcopy); os.chmod(wcopy, 0o644)
    out["world"] = modify("world", os.path.join(WORK, "v2_stacks.plr"), os.path.join(WORK, "v3_world_spawn.plr"), world=wcopy, spawn=(2102, 306))
    for case, f in (("v1", "v1_starter.plr"), ("v1same", "v1_samename.plr"), ("v2", "v2_stacks.plr"), ("v3", "v3_world_spawn.plr")):
        out["reload_" + case] = reload(case, os.path.join(WORK, f))
    out["files"] = {os.path.basename(f): dict(sha256=sha(f), size=os.path.getsize(f)) for f in sorted(glob.glob(os.path.join(WORK, "*.plr*")))}
    json.dump(out, open(os.path.join(WORK, "plr_results.json"), "w"), indent=1, default=str)
    for k in ("reload_v1", "reload_v2", "reload_v3"):
        r = out[k]["reloaded"]
        print(k, r["name"], "life", r["statLife"], "/", r["statLifeMax"], "dead", r["dead"], "inv", [(i, t, n, p) for i, (t, n, p) in enumerate(r["inventory"]) if t], "sp", [(r["spX%d" % i], r["spY%d" % i], r["spI%d" % i]) for i in range(2)])
    print(json.dumps(out["files"], indent=1))
