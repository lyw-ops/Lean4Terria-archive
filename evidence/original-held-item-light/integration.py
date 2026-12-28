"""Caller prototype: a PRIVATE copy of Lean4Terria/OriginalSession.lean that calls
OriginalHeldItemLight.emit at the documented place, rebuilt and linked with the unmodified client-caller
Replay.lean, and run strictly over the existing real `Player.Update` traces of
.lake/client-caller-integration/run-*/ (read-only inputs). Nothing outside this directory is written.

This is evidence for INTERFACE.md, not a production change: the root session owns OriginalSession.lean.

usage: integration.py [scenario ...]
"""
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
CALLER = REPO / ".lake/client-caller-integration"
OUT = HERE / "integration"
S = "OriginalSession"
M = "OriginalHeldItemLight"

HELPER = '''/-- PROTOTYPE (private copy): `ItemCheck` IL_0852 `ItemCheck_EmitHeldItemLight(inventory[selectedItem])`.
The headless host has no window: `Dust.NewDust` returns its sentinel and `ItemCheck_ApplyHoldStyle`
takes its dedicated-server branch. -/
private def State.emitHeldItemLight (state : State) (selected : Nat)
    (viewport : Option OriginalForestGuideArrow.Viewport) : State :=
  let item := ((state.equipped selected).map (·.item.toNat)).getD 0
  let body := state.player.body
  let holder : OriginalHeldItemLight.Holder := {
    position := body.position, width := body.width, height := body.height, velocity := body.velocity
    direction := state.player.direction, wet := state.playerLiquid.wet
    itemAnimation := state.itemUse.itemAnimation, itemLocation := body.position }
  let holder := { holder with
    itemLocation := OriginalHeldItemLight.locate viewport.isNone item ⟨0, 0⟩ holder state.itemUse.itemAnimationMax }
  let pool := { state.combat.dustPool viewport with enabled := viewport.isSome }
  let out := OriginalHeldItemLight.emit item holder {} {} pool state.itemRandom
  { state with
    itemRandom := out.random
    combat := { state.combat with guideDust := state.combat.guideDust ++ out.dust } }

'''

EDITS = [
    ("import Lean4Terria.OriginalBankMining\n", "import Lean4Terria.OriginalBankMining\nimport Lean4Terria.OriginalHeldItemLight\n"),
    ("private def State.updatePlayer (state : State) (grid : Grid) (input : Controls) (selected : Nat)\n",
     HELPER + "private def State.updatePlayer (state : State) (grid : Grid) (input : Controls) (selected : Nat)\n"),
    ("      if before ≤ 1 && used.itemUse.itemAnimation > before then\n"
     "        { used with lastItemUseAttemptSuccess := true }\n"
     "      else used\n",
     "      let used := if before ≤ 1 && used.itemUse.itemAnimation > before then\n"
     "          { used with lastItemUseAttemptSuccess := true }\n"
     "        else used\n"
     "      -- IL_083a..0852: not on the update an item was dropped; after the start and the decrement.\n"
     "      used.emitHeldItemLight selected viewport\n"),
]

CALL = EDITS[2][1]
# Caller mistakes (compiled and linked like the prototype; they must be rejected by the same traces).
BEFORE_DECAY = ("  let state := if !crowdControlled && (state.equipped selected).all (·.item != 2269) then\n",
                "  let state := if !crowdControlled && !state.throwAnimation && !health.dead then\n"
                "      state.emitHeldItemLight selected viewport else state\n"
                "  let state := if !crowdControlled && (state.equipped selected).all (·.item != 2269) then\n")
# The variant without the call is the control: it must reproduce the recorded production differences.
VARIANTS = {
    "with-held-item-light": EDITS,
    "control-production": [],
    "mistake-emit-before-revolver-decay": EDITS[:2] + [BEFORE_DECAY],
    "mistake-window-pool-on-headless-host":
        EDITS[:2] + [(EDITS[2][0], CALL.replace("used.emitHeldItemLight selected viewport",
                                               "used.emitHeldItemLight selected (some ⟨used.player.body.position, 1920, 1080⟩)"))],
    "mistake-emit-twice":
        EDITS[:2] + [(EDITS[2][0], CALL.replace("used.emitHeldItemLight selected viewport",
                                               "(used.emitHeldItemLight selected viewport).emitHeldItemLight selected viewport"))],
}
SCENARIOS = ["b_peace_water", "f_surface", "h_torch_surface", "h_torch_dungeon", "b_shadow", "a_hotbar", "c_draws",
             "d_mouse", "e_drop", "e2_drop_held", "e3_right_click_drop", "y_entry_order", "y_entry_blackfade",
             "x_candle_use"]


def lake_env():
    out = subprocess.run(["lake", "env"], cwd=REPO, capture_output=True, text=True, check=True).stdout
    env = dict(os.environ)
    env.update(line.split("=", 1) for line in out.splitlines() if "=" in line)
    env["LEAN_CC"] = "/usr/bin/clang"
    return env


def build(name, edits, env):
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    lean, leanc = env["LEAN"], str(Path(env["LEAN"]).with_name("leanc"))

    def call(args, log):
        log.write("$ " + " ".join(map(str, args)) + "\n")
        log.flush()
        return subprocess.run(list(map(str, args)), cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT).returncode

    text = (REPO / f"Lean4Terria/{S}.lean").read_text()
    for old, new in edits:
        assert text.count(old) == 1, (text.count(old), old)
        text = text.replace(old, new)
    source = d / f"{S}.lean"
    source.write_text(text)
    module_setup = json.loads((REPO / f".lake/build/ir/Lean4Terria/{M}.setup.json").read_text())
    setup = json.loads((REPO / f".lake/build/ir/Lean4Terria/{S}.setup.json").read_text())
    with (d / "build.log").open("w") as log:
        # A private build of the module itself, so the linked object is exactly this source.
        m_olean, m_c, m_o = d / f"{M}.olean", d / f"{M}.c", d / f"{M}.o"
        (d / f"{M}.setup.json").write_text(json.dumps(module_setup))
        assert call([lean, "--setup", d / f"{M}.setup.json", "-c", m_c, "-o", m_olean, REPO / f"Lean4Terria/{M}.lean"], log) == 0
        assert call([leanc, "-O3", "-c", m_c, "-o", m_o, "-mmacosx-version-min=15.0"], log) == 0
        setup["importArts"].update(module_setup["importArts"])
        setup["importArts"][f"Lean4Terria.{M}"] = [[str(m_olean)]]
        (d / f"{S}.setup.json").write_text(json.dumps(setup))
        olean, c, o = d / f"{S}.olean", d / f"{S}.c", d / f"{S}.o"
        assert call([lean, "--setup", d / f"{S}.setup.json", "-c", c, "-o", olean, source], log) == 0, "session elaboration failed"
        assert call([leanc, "-O3", "-c", c, "-o", o, "-mmacosx-version-min=15.0"], log) == 0
        arts = dict(setup["importArts"])
        arts[f"Lean4Terria.{S}"] = [[str(olean)]]
        (d / "Replay.setup.json").write_text(json.dumps(dict(name="ClientReplay", isModule=False, plugins=[], dynlibs=[],
                                                             options={}, importArts=arts)))
        assert call([lean, "--setup", d / "Replay.setup.json", "-c", d / "Replay.c", "-o", d / "Replay.olean",
                     CALLER / "Replay.lean"], log) == 0, "replay elaboration failed"
        assert call([leanc, "-O3", "-c", d / "Replay.c", "-o", d / "Replay.o", "-mmacosx-version-min=15.0"], log) == 0
        rsp = (REPO / ".lake/build/bin/lean4terria.rsp").read_text()
        main = str(REPO / ".lake/build/ir/Main.c.o.export")
        session = str(REPO / f".lake/build/ir/Lean4Terria/{S}.c.o.export")
        assert rsp.count(main) == 1 and rsp.count(session) == 1 and M not in rsp
        rsp = rsp.replace(f'"{main}"', f'"{d / "Replay.o"}" "{m_o}"').replace(session, str(o))
        (d / "link.rsp").write_text(rsp)
        assert call([leanc, "-o", d / "client-replay", "@" + str(d / "link.rsp"), "-mmacosx-version-min=15.0"], log) == 0, "link failed"
    hashes = subprocess.run(["shasum", "-a", "256", str(REPO / f"Lean4Terria/{S}.lean"), str(source),
                             str(REPO / f"Lean4Terria/{M}.lean"), str(CALLER / "Replay.lean"), str(d / "client-replay")],
                            capture_output=True, text=True, check=True).stdout
    (d / "source-sha256.txt").write_text(hashes)
    return d / "client-replay"


def run(binary, scenario):
    # h_* traces are this directory's own captures (session-host/, a private copy of the caller capture).
    runs = sorted(CALLER.glob(f"run-{scenario}-*")) + sorted((HERE / "session-host").glob(f"run-{scenario}-*"))
    assert len(runs) == 1, (scenario, runs)
    result = subprocess.run([str(binary), str(runs[0] / "world.wld"), str(runs[0] / "native.json")],
                            capture_output=True, text=True, timeout=1800)
    return runs[0].name, result.returncode, result.stdout + result.stderr


if __name__ == "__main__":
    wanted = sys.argv[1:] or SCENARIOS
    env = lake_env()
    summary = {}
    for name, edits in VARIANTS.items():
        binary = build(name, edits, env)
        summary[name] = {}
        for scenario in wanted:
            folder, code, text = run(binary, scenario)
            (OUT / name / f"replay-strict-{scenario}.log").write_text(text)
            lines = [line[:300] for line in text.splitlines() if line.startswith(("PASS", "TOLERATED", "uncaught exception"))]
            assert lines, (name, scenario, text[-400:])
            summary[name][scenario] = dict(run=folder, exit=code, lines=lines)
            print(name, scenario, code, *lines, sep="\n  ", flush=True)
    (OUT / "results.json").write_text(json.dumps(summary, indent=1) + "\n")
