"""Compiled negative controls for the client caller wiring.

Each mutant is a private copy of a production source with one caller mistake. It is elaborated with the
root's own module setup (`.lake/build/ir/Lean4Terria/<Module>.setup.json`, import paths redirected to the
private mutant oleans where needed), compiled to an object, and linked with a Replay.lean that is
re-elaborated against the mutant olean. Nothing under `Lean4Terria/` or `.lake/build` is written.
A mutant only counts when it compiled, linked, and the replay then rejected it at runtime with a
MISMATCH on a field outside the scenario's declared tolerated classes.

usage: mutations.py [name ...]
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import baseline

S = "OriginalSession"
F = "OriginalForest"

# name, what the mistake is, [(module, old, new)]
# The same private pipeline with no edit at all: it must pass every scenario (pipeline control, not a mutant).
CONTROL = ("control-unmodified", "no edit: the private rebuild of the production source must still pass", [])

MUTANTS = [
    ("cursor-priority-held-item",
     "HeldItem reads the cursor item first instead of inventory[selectedItem]",
     [(S, "  if state.selectionLive then state.inventorySlot selected\n",
          "  if state.selectionLive then state.mouseItem.or (state.inventorySlot selected)\n")]),
    ("scan-at-every-update-end",
     "the client keeps the headless host's scene scan at the end of every update",
     [(S, "  if client.isSome then state else\n  { state with forest := state.forest.map fun forest =>",
          "  { state with forest := state.forest.map fun forest =>")]),
    ("scan-cache-key-dropped",
     "SceneMetrics.Scan rescans (and re-adds the held item) even when GameUpdateCount and centre repeat",
     [(F, "    m.lastScanTime == count && m.center.1 == center.1 && m.center.2 == center.2\n",
          "    false && m.lastScanTime == count && m.center.1 == center.1 && m.center.2 == center.2\n"),
      (F, "OriginalSceneWaterStyle.scan world state.sceneMetrics count center visualArea",
          "OriginalSceneWaterStyle.scan world none count center visualArea")]),
    ("scan-cache-ignores-update-count",
     "the AddPlayerEffects cache test only compares the centre",
     [(F, "    m.lastScanTime == count && m.center.1 == center.1 && m.center.2 == center.2\n",
          "    m.center.1 == center.1 && m.center.2 == center.2\n")]),
    ("buffered-change-does-not-gate-start",
     "ItemCheck's start gate ignores SelectedItemState.HasBufferedChange",
     [(S, "  let noStart := state.health.noItems || (state.selectionLive && state.selection.hasBuffered)\n",
          "  let noStart := state.health.noItems\n")]),
    ("block-mouse-not-persisted",
     "CopyInto's MouseLeft branch does not see the previous Main.blockMouse",
     [(S, "    OriginalSelectedItemState.mouseControls state.blockMouse client.mouseLeft client.mouseInterface\n",
          "    OriginalSelectedItemState.mouseControls false client.mouseLeft client.mouseInterface\n")]),
    ("clock-by-update-count-mod-4",
     "the scene scan follows GameUpdateCount % 4 instead of the LightingEngine state",
     [(S, "  if step.updateSceneMetrics then state.mainUpdateSceneMetrics camera else state\n",
          "  if state.updateCount % 4 == 1 then state.mainUpdateSceneMetrics camera else state\n")]),
    ("selection-update-before-drop-item-check",
     "SelectedItemState.Update runs before dropItemCheck",
     [(S, "  let state := match throwInput with\n    | some throwInput => state.checkThrow grid throwInput held\n    | none => state\n"
          "  let (state, held) := match client with\n    | some client => state.clientSelectionUpdate client held\n    | none => (state, held)\n",
          "  let (state, heldAfter) := match client with\n    | some client => state.clientSelectionUpdate client held\n    | none => (state, held)\n"
          "  let state := match throwInput with\n    | some throwInput => state.checkThrow grid throwInput held\n    | none => state\n"
          "  let held := heldAfter\n")]),
    ("render-now-single-pass",
     "a renderNow draw runs one LightTiles instead of three",
     [(S, "  let state := if state.renderNow then\n      let marked (state : State) : State :=",
          "  let state := if false && state.renderNow then\n      let marked (state : State) : State :=")]),
    ("select-keeps-afk-counter",
     "a Select call does not zero the AFK counter",
     [(S, "    let forest := if client.any (!·.selects.isEmpty) then { forest with afkCounter := 0 } else forest\n",
          "    let forest := if false && client.any (!·.selects.isEmpty) then { forest with afkCounter := 0 } else forest\n")]),
    ("interface-does-not-arm-delay-use",
     "Player.Update IL_1c0c does not set delayUseItem while the cursor is over an interface",
     [(S, "    { state with throwDelayUse := state.throwDelayUse || client.mouseInterface }\n",
          "    { state with throwDelayUse := state.throwDelayUse }\n")]),
    ("update-count-incremented-after-scan-base",
     "GameUpdateCount is one behind (incremented at the end of the update instead of first)",
     [(S, "  let count := gameUpdateCount.getD (65536 + state.updateCount)\n", "  let count := gameUpdateCount.getD (65535 + state.updateCount)\n")]),
    ("selection-change-keeps-item-time",
     "OnSelectionChanged does not reset itemTime / itemTimeMax",
     [(S, "    let itemUse := if out.changed then\n        { state.itemUse with itemTime := context.itemTime.toNat, itemTimeMax := context.itemTimeMax.toNat }\n      else state.itemUse\n",
          "    let itemUse := state.itemUse\n"),
      (S, "    let use := if out.changed then\n        { use with itemTime := context.itemTime.toNat, itemTimeMax := context.itemTimeMax.toNat }\n      else use\n",
          "")]),
    ("release-use-item-not-written-back",
     "OnSelectionChanged's releaseUseItem = true is not written back to the item-use state",
     [(S, "    let use := { state.combat.use with releaseUseItem := context.releaseUseItem }\n",
          "    let use := state.combat.use\n")]),
    ("buff-refresh-reads-live-held-item",
     "the candle buff refresh ORs the currently held item instead of using the scanned flags",
     [(S, "  let zones := (state.forest.map (·.candleZones)).getD {}\n",
          "  let zones : OriginalCandleBuffs.Zones := (state.forest.map (fun (forest : OriginalForest.State) => forest.candleZones)).getD {}\n"
          "  let zones := zones.withHeld state.heldType\n")]),
    ("scan-without-perspective-player",
     "Main.UpdateSceneMetrics scans without the PerspectivePlayer's held item",
     [(S, "        state.heldType (some area) camera.skyblockLowTiles (some count)) }",
          "        0 (some area) camera.skyblockLowTiles (some count)) }")]),
    ("scan-reads-remembered-hotbar",
     "AddPlayerEffects reads inventory[Hotbar] instead of inventory[selectedItem]",
     [(S, "  ((state.equipped state.selection.selected).map (·.item.toNat)).getD 0\n",
          "  ((state.equipped state.selection.hotbar).map (·.item.toNat)).getD 0\n")]),
    ("dropped-item-does-not-delay-use",
     "DropSelectedItem does not set delayUseItem",
     [(S, "    throwDelayUse := drop.blockedItemUse || (held && state.throwDelayUse) }",
          "    throwDelayUse := held && state.throwDelayUse }")]),
    # Added by the root session after its fixes for the reported differences 1 and 3.
    ("entry-map-delay-zero",
     "enterClient does not carry WorldGen.clearWorld's Main.mapDelay = 2",
     [(S, "    sceneClock := { state.sceneClock with mapDelay := 2 }\n",
          "    sceneClock := { state.sceneClock with mapDelay := 0 }\n")]),
    ("respawn-always-black-fade",
     "Player.Spawn cuts through the black fade at any distance",
     [(S, "  if distance ≥ diagonal / 2 + 100 then\n", "  if distance ≥ 0 then\n")]),
    ("respawn-never-black-fade",
     "Player.Spawn never reaches BlackFadeCameraTeleport",
     [(S, "  if distance ≥ diagonal / 2 + 100 then\n", "  if distance < 0 then\n")]),
    ("respawn-resets-release-use-item",
     "the respawn resets releaseUseItem to true",
     [(S, "      use := if state.selectionLive then { releaseUseItem := state.combat.use.releaseUseItem } else {}\n",
          "      use := {}\n")]),
    ("entry-release-use-item-true",
     "a new client player starts with releaseUseItem = true",
     [(S, "    combat := { state.combat with use := { state.combat.use with releaseUseItem := false } } }",
          "    combat := { state.combat with use := { state.combat.use with releaseUseItem := true } } }")]),
    ("afk-counted-before-drop-item-check",
     "the AFK test ignores the SetItemAnimation(10) a drop made earlier in the same update",
     [(S, "    forest.trackAfk state.player.body false state.itemUse.itemAnimation input\n",
          "    forest.trackAfk state.player.body false (if state.throwStarted then 0 else state.itemUse.itemAnimation) input\n")]),
]

ENV = None


def lake_env():
    global ENV
    if ENV is None:
        out = subprocess.run(["lake", "env"], cwd=REPO, capture_output=True, text=True, check=True).stdout
        ENV = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
        ENV["LEAN_CC"] = "/usr/bin/clang"
    return ENV


def call(args, log):
    log.write("$ " + " ".join(map(str, args)) + "\n"); log.flush()
    return subprocess.run(list(map(str, args)), cwd=REPO, env=lake_env(), stdout=log, stderr=subprocess.STDOUT).returncode


def setup_for(module, overrides, d):
    setup = json.loads((REPO / f".lake/build/ir/Lean4Terria/{module}.setup.json").read_text())
    for name, olean in overrides.items():
        if name in setup["importArts"]:
            setup["importArts"][name] = [[str(olean)]]
    path = d / f"{module}.setup.json"
    path.write_text(json.dumps(setup))
    return path, setup


def build(name, edits):
    d = HERE / "mutants" / name
    d.mkdir(parents=True, exist_ok=True)
    env = lake_env()
    lean, leanc = env["LEAN"], str(Path(env["LEAN"]).with_name("leanc"))
    modules = [F, S] if any(m == F for m, _, _ in edits) else [S]
    overrides, objects = {}, {}
    with (d / "build.log").open("w") as log:
        for module in modules:
            text = (REPO / f"Lean4Terria/{module}.lean").read_text()
            for target, old, new in edits:
                if target == module:
                    assert text.count(old) == 1, (name, module, text.count(old), old)
                    text = text.replace(old, new)
            source = d / f"{module}.lean"
            source.write_text(text)
            setup, _ = setup_for(module, overrides, d)
            olean, c, o = d / f"{module}.olean", d / f"{module}.c", d / f"{module}.o"
            if call([lean, "--setup", setup, "-c", c, "-o", olean, source], log):
                return d, False, "elaboration failed"
            if call([leanc, "-O3", "-c", c, "-o", o, "-mmacosx-version-min=15.0"], log):
                return d, False, "C compilation failed"
            overrides[f"Lean4Terria.{module}"] = olean
            objects[module] = o
        # Replay.lean is elaborated against the mutant oleans, so nothing inlined from the originals survives.
        _, base = setup_for(S, overrides, d)
        arts = dict(base["importArts"])
        arts["Lean4Terria.OriginalSession"] = [[str(overrides["Lean4Terria.OriginalSession"])]]
        replay_setup = d / "Replay.setup.json"
        replay_setup.write_text(json.dumps(dict(name="ClientReplay", isModule=False, plugins=[], dynlibs=[], options={},
                                                importArts=arts)))
        if call([lean, "--setup", replay_setup, "-c", d / "Replay.c", "-o", d / "Replay.olean", HERE / "Replay.lean"], log):
            return d, False, "replay elaboration failed"
        if call([leanc, "-O3", "-c", d / "Replay.c", "-o", d / "Replay.o", "-mmacosx-version-min=15.0"], log):
            return d, False, "replay C compilation failed"
        rsp = (REPO / ".lake/build/bin/lean4terria.rsp").read_text()
        swaps = {str(REPO / ".lake/build/ir/Main.c.o.export"): d / "Replay.o"}
        for module, o in objects.items():
            swaps[str(REPO / f".lake/build/ir/Lean4Terria/{module}.c.o.export")] = o
        for old, new in swaps.items():
            assert rsp.count(old) == 1, old
            rsp = rsp.replace(old, str(new))
        (d / "link.rsp").write_text(rsp)
        if call([leanc, "-o", d / "client-replay", "@" + str(d / "link.rsp"), "-mmacosx-version-min=15.0"], log):
            return d, False, "link failed"
    return d, True, ""


def judge(name, description, edits):
    d, compiled, why = build(name, edits)
    result = dict(name=name, mistake=description, modules=sorted({m for m, _, _ in edits}), compiled=compiled)
    if not compiled:
        result.update(detected=False, note=why + " (not counted)")
        return result
    rejected = []
    for scenario, classes in baseline.SCENARIOS.items():
        if classes is None:
            continue
        code, text = baseline.replay(d / "client-replay", scenario, True)
        (d / f"replay-{scenario}.log").write_text(text)
        lines = [line for line in text.splitlines() if "uncaught exception" in line]
        if code != 0:
            assert lines and "MISMATCH" in lines[0], (name, scenario, text[-2000:])
            rejected.append(dict(scenario=scenario, first=lines[0][:300]))
        else:
            assert "PASS" in text, (name, scenario)
    result.update(detected=bool(rejected), rejectedBy=[r["scenario"] for r in rejected],
                  firstDifference=rejected[0] if rejected else None, all=rejected)
    return result


if __name__ == "__main__":
    wanted = set(sys.argv[1:])
    chosen = [m for m in [CONTROL] + MUTANTS if not wanted or m[0] in wanted]
    lake_env()
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda m: judge(*m), chosen))
    for r in results:
        print("DETECTED" if r["detected"] else ("NOT COMPILED" if not r["compiled"] else "SURVIVED"), r["name"],
              (r.get("firstDifference") or {}).get("scenario", ""), (r.get("firstDifference") or {}).get("first", r.get("note", "")),
              flush=True)
    if not wanted:
        (HERE / "mutation-results.json").write_text(json.dumps(results, indent=1) + "\n")
