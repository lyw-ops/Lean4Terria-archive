"""Private full-session replay of Main's hurt captures with this delivery's spawn module.

Source: the frozen closure Main last accepted for these replays
(`forest-desktop-integration/pickup-dust-client/hurt-frozen-build-r4/source`, bound by
`hurt-runtime/replay-strict/binding.json`). It is COPIED (never edited in place) into
`hurt-mirror/<variant>/`:

  A  frozen sources + current Lean4Terria/OriginalForestSpawn.lean + OriginalLuck.lean
     (no caller change: the session still passes luck 0)
  B  A + an INTEGRATION PREVIEW in the mirror copies of OriginalForest.lean / OriginalSession.lean:
     the spawner receives OriginalLuck.recalculate { equipmentBasedLuckBonus := <this update's
     equipment effects> }. Every other luck factor is 0 in these captures' state (forest surface,
     no biome torches, ladybug, coins, potions, kite, pearl, lanterns, gnome, stink, mirror); the
     preview does NOT model them. It is evidence for Main, not a delivered caller.

The replay driver is a byte copy of hurt-runtime/replay-strict/Replay.lean; native link inputs
(desktop.o, terraria_player_crypto.o, libraylib.a, frameworks, libs) are Main's frozen ones,
used read-only and hashed. Trace preparation follows run-replays-strict.py exactly.

    python3 -I hurt_mirror.py build VARIANT      # copy + private build
    python3 -I hurt_mirror.py run VARIANT RUN_DIR...
"""
from pathlib import Path
import datetime, hashlib, json, os, shutil, subprocess, sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder  # noqa: E402

REPO = builder.REPO
FROZEN = REPO / ".lake/forest-desktop-integration/pickup-dust-client/hurt-frozen-build-r4"
STRICT = REPO / ".lake/forest-desktop-integration/hurt-runtime/replay-strict"
MIRROR = HERE / "hurt-mirror"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

FOREST_OLD = '''    (body : Body) (dead : Bool) (heldItem : UInt16)
    (combat : OriginalCombat.State) : State × OriginalCombat.State :='''
FOREST_NEW = '''    (body : Body) (dead : Bool) (heldItem : UInt16)
    (combat : OriginalCombat.State) (luck : Float32 := 0) : State × OriginalCombat.State :='''
FOREST_OLD2 = '''    townNPCs := state.townNPCs, heldItem := heldItem.toNat, afkCounter := state.afkCounter'''
FOREST_NEW2 = '''    townNPCs := state.townNPCs, heldItem := heldItem.toNat, afkCounter := state.afkCounter, luck'''
SESSION_OLD = '''      let (forest, combat) := forest.spawn state.terrain world body state.health.dead heldItem state.combat'''
SESSION_NEW = '''      -- INTEGRATION PREVIEW (private mirror only): Player.luck from this update's equipment.
      let luck := (state.equipmentEffects.map fun e =>
        OriginalLuck.recalculate { equipmentBasedLuckBonus := e.equipmentBasedLuckBonus }).getD 0
      let (forest, combat) := forest.spawn state.terrain world body state.health.dead heldItem state.combat luck'''
SESSION_IMPORT_OLD = "import Lean4Terria.OriginalForest\n"
SESSION_IMPORT_NEW = "import Lean4Terria.OriginalForest\nimport Lean4Terria.OriginalLuck\n"


def patch(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, (path, old[:50], text.count(old))
    path.write_text(text.replace(old, new))


def prepare(variant):
    tree = MIRROR / variant
    tree.mkdir(parents=True, exist_ok=False)
    shutil.copytree(FROZEN / "source/Lean4Terria", tree / "Lean4Terria")
    frozen_spawn = tree / "Lean4Terria/OriginalForestSpawn.lean"
    before = sha(frozen_spawn)
    shutil.copyfile(REPO / "Lean4Terria/OriginalForestSpawn.lean", frozen_spawn)
    shutil.copyfile(REPO / "Lean4Terria/OriginalLuck.lean", tree / "Lean4Terria/OriginalLuck.lean")
    if variant == "B":
        patch(tree / "Lean4Terria/OriginalForest.lean", FOREST_OLD, FOREST_NEW)
        patch(tree / "Lean4Terria/OriginalForest.lean", FOREST_OLD2, FOREST_NEW2)
        patch(tree / "Lean4Terria/OriginalSession.lean", SESSION_IMPORT_OLD, SESSION_IMPORT_NEW)
        patch(tree / "Lean4Terria/OriginalSession.lean", SESSION_OLD, SESSION_NEW)
    driver = MIRROR / "Replay.lean"
    if not driver.exists():
        shutil.copyfile(STRICT / "Replay.lean", driver)
    binding = json.loads((STRICT / "binding.json").read_text())
    assert sha(driver) == binding["replaySourceSha256"], "driver is not the bound replay source"
    changed = {str(p.relative_to(tree)): sha(p) for p in sorted((tree / "Lean4Terria").rglob("*.lean"))
               if not (FROZEN / "source" / p.relative_to(tree)).exists()
               or sha(p) != sha(FROZEN / "source" / p.relative_to(tree))}
    (tree / "mirror-manifest.json").write_text(json.dumps({
        "variant": variant, "frozenSource": str(FROZEN / "source"), "frozenSpawnSha256": before,
        "driverSha256": sha(driver), "changedFromFrozen": changed}, indent=2) + "\n")
    return tree


def link_extra():
    lines = (STRICT / "Replay.rsp").read_text().split()
    out, skip = [], True
    for x in lines:
        if x.endswith(".c.o.export") or x.endswith("/Replay.o"):
            continue
        out.append(x)
    return out


def build(variant):
    tree = prepare(variant)
    exe = builder.build(MIRROR / f"build-{variant}", str(MIRROR / "Replay.lean"), roots=(),
                        source_root=tree, link_extra=link_extra(), jobs=6)
    print(exe)


def run(variant, runs):
    exe = MIRROR / f"build-{variant}/Replay"
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + str(os.getpid())
    out = MIRROR / f"replay-{variant}-{stamp}"
    out.mkdir()
    receipt = json.loads((MIRROR / f"build-{variant}/receipt.json").read_text())
    results = []
    for arg in runs:
        r = Path(arg).resolve()
        native = json.loads((r / "native.json").read_text())
        native["declaredClientEvents"] = str(r / "client-events.ndjson")
        native["declaredTextures"] = json.loads((r / "textures.json").read_text())
        native["declaredNormalizedLights"] = True
        trace = out / (r.name + "-declared.json")
        trace.write_text(json.dumps(native) + "\n")
        log = out / (r.name + ".log")
        with log.open("w") as stream:
            p = subprocess.run([str(exe), str(r / "world.wld"), str(trace)], cwd=REPO, stdout=stream, stderr=subprocess.STDOUT)
        results.append({"run": str(r), "nativeSha256": sha(r / "native.json"), "scenario": native["scenario"],
                        "frames": len(native["rows"]), "exitCode": p.returncode, "tail": log.read_text()[-1500:]})
        print(native["scenario"], p.returncode, results[-1]["tail"][-300:].strip().replace("\n", " | "), flush=True)
    (out / "results.json").write_text(json.dumps({"variant": variant, "executableSha256": receipt["executable"]["sha256"],
                                                  "results": results}, indent=2) + "\n")
    print("RESULTS", out / "results.json")


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build(sys.argv[2])
    else:
        run(sys.argv[2], sys.argv[3:])
