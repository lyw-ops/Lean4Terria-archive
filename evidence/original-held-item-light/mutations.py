"""Compiled-and-linked negative controls for Lean4Terria/OriginalHeldItemLight.lean.

Each mutant is a private copy of the production source with one mistake. It is elaborated, compiled to an
object and linked with a Replay.lean re-elaborated against the mutant olean (build.py), then run over the
native run directory. A mutant counts only when that whole pipeline built and the binary then exited
non-zero with a MISMATCH against the original data. Compile or link failures are recorded and not counted.
The unmodified source goes through the same private pipeline first and must pass.

usage: mutations.py <run-dir> [name ...]
"""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import build as builder

SOURCE = REPO / "Lean4Terria/OriginalHeldItemLight.lean"

# name, the mistake, [(old, new)]
MUTANTS = [
    ("water-candle-bound-20", "the Water Candle rolls Next(20) like an ordinary candle",
     [("let bound := if animating then 7 else if candle then 20 else 10", "let bound := if animating then 7 else 20")]),
    ("candle-animation-bound-ignored", "the candle roll stays at its idle bound while itemAnimation > 0",
     [("let bound := if animating then 7 else if candle then 20 else 10", "let bound := if candle then 20 else 10")]),
    ("torch-bound-20", "a torch rolls Next(20) instead of Next(30)",
     [("let bound := if animating then 7 else 30", "let bound := if animating then 7 else 20")]),
    ("peace-animation-bound-ignored", "the Peace Candle keeps Next(10) during the placement swing",
     [("    let bound := if animating then 7 else 10\n", "    let bound := 10\n")]),
    ("no-gravity-roll-after-sentinel", "Main.rand.Next(3) is skipped when NewDust returned its sentinel",
     [("  let (gravity, random) := random.next 0 3\n",
       "  let (gravity, random) := if created.isNone then ((0 : Int), random) else random.next 0 3\n")]),
    ("stealth-gate-dropped", "the dust roll ignores Player.stealth < 1",
     [("  if !(p.stealth ≥ 1) then { random, pool } else\n", "  if false then { random, pool } else\n")]),
    ("peace-keeps-item-location", "the Peace Candle does not move Player.itemLocation",
     [("    let location : Vector := ⟨location.x - single (p.direction * 4), location.y⟩\n",
       "    let location : Vector := ⟨location.x, location.y⟩\n")]),
    ("peace-candle-emits-when-wet", "the Peace / Shadow Candle branch ignores Entity.wet",
     [("    if p.wet || p.pulley then return idle\n", "    if p.pulley then return idle\n")]),
    ("water-candle-stops-when-wet", "the Water Candle is extinguished by water like a candle",
     [("    if (candle && p.wet) || p.pulley then return idle\n", "    if p.wet || p.pulley then return idle\n")]),
    ("flame-speed-redraw-omitted", "NewDust does not draw Next(-10, 6) for the flame dust types",
     [("    if redrawsSpeed request.typeId then\n", "    if false then\n")]),
    ("dust-edit-order", "the caller subtracts 1.5 before scaling the dust velocity",
     [("dust.velocity.y * 0.3 - 1.5", "(dust.velocity.y - 1.5) * 0.3")]),
    ("gravity-roll-inverted", "noGravity is set when Next(3) is zero",
     [("    let dust := if gravity != 0 then { dust with noGravity := true } else dust\n",
       "    let dust := if gravity == 0 then { dust with noGravity := true } else dust\n")]),
    ("rotated-point-without-gfx", "RotatedRelativePoint does not add gfxOffY to the point",
     [("  let point : Vector := ⟨point.x, point.y + p.gfxOffY⟩\n", "  let point : Vector := ⟨point.x, point.y⟩\n")]),
    ("candle-dust-uses-torch-offsets", "candle dust starts at the torch offsets (-16 / +6)",
     [("(⟨if left then location.x - 12 else location.x + 4, location.y - 20 * p.gravDir⟩ : Vector) + p.mountOffset",
       "(⟨if left then location.x - 16 else location.x + 6, location.y - 20 * p.gravDir⟩ : Vector) + p.mountOffset")]),
    ("atlas-row-missing", "dust types above 99 keep the unwrapped atlas frame",
     [("    let bank : Int := request.typeId / 100\n", "    let bank : Int := 0\n")]),
    ("rainbow-dust-keeps-gravity", "Rainbow Torch dust is not forced to noGravity",
     [("        { dust with request := { dust.request with color }, noGravity := true }\n",
       "        { dust with request := { dust.request with color } }\n")]),
    ("hold-location-ignores-texture", "the window client uses the dedicated-server 20 px hold offset",
     [("      let x := middle + (single frame.width * 0.5 + 2) * direction\n", "      let x := middle + 20 * direction\n")]),
    ("swing-phase-threshold", "the first swing phase ends at a quarter instead of 0.333",
     [("    if animation < full * 0.333 then\n", "    if animation < full * 0.25 then\n")]),
    ("flame-dust-gravity", "flame dust falls with the ordinary 0.1 instead of 0.05",
     [("if dust.noGravity then velocity else ⟨velocity.x, velocity.y + 0.05⟩", "if dust.noGravity then velocity else ⟨velocity.x, velocity.y + 0.1⟩")]),
    ("peace-dust-light-style", "Peace Candle dust lights with torch style 14",
     [("else if typeId == 242 then some (15, 1, 1)", "else if typeId == 242 then some (14, 1, 1)")]),
    ("happy-fun-torch-ignored", "happyFunTorchTime does not silence the held torch",
     [("    if p.pulley || p.happyFunTorchTime then return idle\n", "    if p.pulley then return idle\n")]),
    ("biome-torch-order", "the dungeon is tested before the shimmer in BiomeTorchHoldStyle",
     [("  else if biome.shimmer then 5353\n  else if biome.dungeon then 3004\n",
       "  else if biome.dungeon then 3004\n  else if biome.shimmer then 5353\n")]),
    ("water-torches-extinguished", "Sets.WaterTorches is not consulted for a wet player",
     [("  if (torches.contains itemType && !p.wet) || waterTorches.contains itemType then\n",
       "  if torches.contains itemType && !p.wet then\n")]),
    ("spelunker-timer-threshold", "the Spelunker Glowstick timer wraps after eleven updates",
     [("      spelunkerTimer := if timer ≥ 10 then 0 else timer\n", "      spelunkerTimer := if timer > 10 then 0 else timer\n")]),
    ("viewport-test-dropped", "NewDust is attempted for a position outside the screen margin",
     [("  let (pool, created, random) := newDust pool { position, width := 4, height := 4, typeId, alpha := 100 } random\n",
       "  let (pool, created, random) := newDust { pool with viewport := none } { position, width := 4, height := 4, typeId, alpha := 100 } random\n")]),
    ("torch-light-without-velocity-y", "the torch light position drops Entity.velocity.Y",
     [("location.y - 14 + p.velocity.y⟩ : Vector) +", "location.y - 14⟩ : Vector) +")]),
    ("dust-scale-decay", "UpdateDust shrinks noGravity dust by 0.03 instead of 0.04",
     [("  let scale := if dust.noGravity then scale - 0.04 else scale\n", "  let scale := if dust.noGravity then scale - 0.03 else scale\n")]),
    ("flame-dust-opaque", "Dust.GetAlpha returns the light colour with alpha 255 for flame dust",
     [("then (light &&& 0xffffff00) ||| 25\n", "then (light &&& 0xffffff00) ||| 255\n")]),
    ("gem-dust-alpha-as-flame", "gem torch dust (59..65) takes the flame GetAlpha branch",
     [("  else if redrawsSpeed typeId && !(typeId ≥ 59 && typeId ≤ 65) then (light &&& 0xffffff00) ||| 25\n",
       "  else if redrawsSpeed typeId then (light &&& 0xffffff00) ||| 25\n")]),
    ("water-dust-alpha", "Water Candle dust GetAlpha uses alpha 100 instead of 150",
     [("  if typeId == 172 then 0xfafafa96\n", "  if typeId == 172 then 0xfafafa64\n")]),
    ("screen-bottom-kill-dropped", "dust below the screen stays alive",
     [("    active := !oversized && position.y ≤ view.position.y + single view.height && scale ≥ 0.1\n",
       "    active := !oversized && scale ≥ 0.1\n")]),
]


def replay(binary, run):
    result = subprocess.run([str(binary), str(run)], capture_output=True, text=True, timeout=900)
    return result.returncode, result.stdout + result.stderr


def judge(name, mistake, edits, run):
    text = SOURCE.read_text()
    for old, new in edits:
        assert text.count(old) == 1, (name, text.count(old), old)
        text = text.replace(old, new)
    home = HERE / "mutants" / name
    home.mkdir(parents=True, exist_ok=True)
    source = home / "OriginalHeldItemLight.lean"
    source.write_text(text)
    ok, what = builder.build(home, source)
    result = dict(name=name, mistake=mistake, compiledAndLinked=ok)
    if not ok:
        result.update(detected=False, note=what + " (not counted)")
        return result
    code, output = replay(what, run)
    (home / "replay.log").write_text(output)
    first = next((line for line in output.splitlines() if "MISMATCH" in line), None)
    passed = [line.split(":")[0][5:] for line in output.splitlines() if line.startswith("PASS ") and ":" in line]
    result.update(exit=code, detected=bool(code != 0 and first), firstDifference=(first or "")[:420],
                  passedBefore=len(passed))
    return result


if __name__ == "__main__":
    run = Path(sys.argv[1]).resolve()
    wanted = sys.argv[2:]
    control = HERE / "mutants" / "control-unmodified"
    ok, what = builder.build(control)
    assert ok, what
    code, output = replay(what, run)
    (control / "replay.log").write_text(output)
    assert code == 0 and "MISMATCH" not in output and output.strip().splitlines()[-1].startswith("PASS"), output[-800:]
    print("control-unmodified", output.strip().splitlines()[-1][:160], flush=True)
    results = []
    for name, mistake, edits in MUTANTS:
        if wanted and name not in wanted:
            continue
        r = judge(name, mistake, edits, run)
        results.append(r)
        print(name, "| built" if r["compiledAndLinked"] else "| NOT BUILT", "| detected" if r["detected"] else "| NOT DETECTED",
              "|", r.get("firstDifference", r.get("note", ""))[:200], flush=True)
        if not wanted:
            (HERE / "mutation-results.json").write_text(json.dumps(dict(run=run.name, control="passed", mutants=results), indent=1) + "\n")
    counted = [r for r in results if r["compiledAndLinked"] and r["detected"]]
    print(f"{len(counted)} of {len(results)} mutants compiled, linked and were rejected by the original data")
