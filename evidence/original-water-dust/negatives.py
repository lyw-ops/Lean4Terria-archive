"""Compiled negative controls for Lean4Terria/OriginalWaterDust.lean.

Each mutant edits the REAL formal source (exactly one occurrence of `old` replaced by `new`)
in its own mirror tree `controls/<name>/Lean4Terria/OriginalWaterDust.lean`, is built
through the whole private Lean -> C -> object -> response file -> link pipeline (build.py,
own LEAN_PATH, every module of the closure recompiled), and the linked replay is run
against the positive corpus. A mutant counts only if its build succeeded; it is detected
when the replay exits non-zero. Build failures are recorded and never counted.
Results of EVERY attempt are appended to negative-attempts.ndjson (never rewritten).

    python3 -I negatives.py RESULT_NAME CORPUS [JOBS] [NAME_FILTER]
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder  # noqa: E402

SOURCE = builder.REPO / "Lean4Terria/OriginalWaterDust.lean"
MODULE = "Lean4Terria.OriginalWaterDust"

MUTANTS = [
    # dustWater / birth
    ("dustWater-12-to-33", "dustWater style 12 maps to 33", "| 10 => 123 | 12 => 288 | _ => 33", "| 10 => 123 | _ => 33"),
    ("frame-wrap-y20", "atlas wrap adds 20 rows instead of 30", "fy := i32 (fy + 30)", "fy := i32 (fy + 20)"),
    ("frame-wrap-x900", "atlas wrap subtracts 900", "fx := i32 (fx - 1000)", "fx := i32 (fx - 900)"),
    ("water-override-no-105", "type 105 loses the 33/98..105 override", "(98 ≤ r.typeId && r.typeId ≤ 105)", "(98 ≤ r.typeId && r.typeId ≤ 104)"),
    ("water-override-includes-123", "type 123 gets the override", "if r.typeId == 33 || (98", "if r.typeId == 33 || r.typeId == 123 || (98"),
    ("water-alpha-160", "override alpha 160", "dust := { dust with alpha := 170,", "dust := { dust with alpha := 160,"),
    ("water-velocity-0.6", "override velocity * 0.6", "⟨dust.velocity.x * 0.5, dust.velocity.y * 0.5⟩", "⟨dust.velocity.x * 0.6, dust.velocity.y * 0.5⟩"),
    ("water-no-vy-plus-1", "override drops velocity.Y += 1", "velocity := ⟨v.x, v.y + 1⟩", "velocity := ⟨v.x, v.y⟩"),
    ("birth-min-size-4", "width clamp 4 instead of 5", "let w := if r.width < 5 then 5 else r.width", "let w := if r.width < 4 then 4 else r.width"),
    ("birth-min-size-6", "width clamp 6 instead of 5", "let w := if r.width < 5 then 5 else r.width", "let w := if r.width < 6 then 6 else r.width"),
    ("birth-scale-0.02", "scale roll * 0.02", "let scale := (1 + f32 s * 0.01) * r.scale", "let scale := (1 + f32 s * 0.02) * r.scale"),
    ("birth-row-next4", "frame row drawn from Next(4)", "let (row, random) := random.next 0 3\n", "let (row, random) := random.next 0 4\n"),
    ("birth-firstFrame-false", "firstFrame false at birth", "noLight := false, firstFrame := true }", "noLight := false, firstFrame := false }"),
    ("gate-menu-removed", "menu gate removed", "  if c.gameMenu then return refuse .menu random\n", ""),
    ("gate-paused-removed", "paused gate removed", "  if c.gamePaused then return refuse .paused random\n", ""),
    ("gate-generating-removed", "generation gate removed", "  if c.generatingOrLoading then return refuse .generating random\n", ""),
    ("gate-server-removed", "netMode 2 gate removed", "  if c.netMode == 2 then return refuse .server random\n", ""),
    ("margin-300", "camera margin 300 * (1 - dCount)", "convI4 (400 * (1 - pool.density))", "convI4 (300 * (1 - pool.density))"),
    ("request-box-8", "request box 8 instead of 10", "sx < i32 (px + 10)", "sx < i32 (px + 8)"),
    ("slot-search-from-1", "slot search skips slot 0", "(List.range physicalSlots).find? (fun i => !occupiedAt pool i)", "(List.range physicalSlots).find? (fun i => i > 0 && !occupiedAt pool i)"),
    ("pressure-0.95", "top pressure threshold 0.95", "if index > budget * 0.9 then some (4, (· == 0))", "if index > budget * 0.95 then some (4, (· == 0))"),
    ("pressure-0.8-next4", "0.8 threshold draws Next(4)", "else if index > budget * 0.8 then some (3, (· == 0))", "else if index > budget * 0.8 then some (4, (· == 0))"),
    ("pressure-0.7-keep-zero", "0.7 threshold keeps zero", "else if index > budget * 0.7 then some (2, (· != 0))", "else if index > budget * 0.7 then some (2, (· == 0))"),
    ("pressure-ge", "pressure uses >= at 0.5", "else if index > budget * 0.5 then some (5, (· != 0))", "else if index ≥ budget * 0.5 then some (5, (· != 0))"),
    ("density-not-reset", "low-pressure birth keeps dCount", "  | none => density := 0\n", "  | none => density := density\n"),
    ("full-pool-draws", "full table still draws Next(4)", "    return refuse .full random\n", "    return refuse .full (random.next 0 4).2\n"),
    # rain post-block
    ("post-alpha-40", "post alpha 40", "alpha := 38, velocity, scale := 0.6", "alpha := 40, velocity, scale := 0.6"),
    ("post-velocity-0.11", "post keeps 0.11 of velocity", "⟨dust.velocity.x * 0.1, dust.velocity.y * 0.1⟩", "⟨dust.velocity.x * 0.11, dust.velocity.y * 0.1⟩"),
    ("post-push-0.03", "post rain push 0.03", "-rainVelocity.y * 0.025⟩", "-rainVelocity.y * 0.03⟩"),
    ("post-vy-minus-1.9", "post velocity.Y -= 1.9", "scaled.y + push.y - 2⟩", "scaled.y + push.y - 1.9⟩"),
    ("post-scale-0.5", "post scale 0.5", "velocity, scale := 0.6, noGravity := true }", "velocity, scale := 0.5, noGravity := true }"),
    ("post-position-x-plus", "post position.x += 2", "⟨dust.position.x - 2, dust.position.y + 2⟩", "⟨dust.position.x + 2, dust.position.y + 2⟩"),
    ("post-skips-sentinel", "post-block not applied to the sentinel",
     "  return { result with state := result.state.put result.returnedSlot (splashPost dust request.rainVelocity) }",
     "  if result.returnedSlot == sentinelSlot then return result\n  return { result with state := result.state.put result.returnedSlot (splashPost dust request.rainVelocity) }"),
    # collision callees
    ("solid-ignores-actuated", "SolidCollision treats actuated tiles as solid", "      if tile.actuated then continue\n      let some id := tile.id | continue\n", "      let some id := tile.id | continue\n"),
    ("solid-half-offset-0", "half blocks full height", "let top := f32 (y * 16) + (if half then 8 else 0)", "let top := f32 (y * 16) + (if half then 0 else 0)"),
    ("solid-accepts-top", "platforms count as solid", "if !rules.solid || rules.solidTop then continue", "if !rules.solid then continue"),
    ("wet-flags-swapped", "honey/shimmer flags swapped", "{ honey := kind == some .honey, shimmer := kind == some .shimmer }", "{ honey := kind == some .shimmer, shimmer := kind == some .honey }"),
    ("wet-no-slope-branch", "WetCollision slope branch removed", "if tile.id.isSome && sloped && y > 0 then", "if false && tile.id.isSome && sloped && y > 0 then"),
    ("wet-depth-*3", "liquid surface depth * 3", "let top := f32 (y * 16) + depth * 2", "let top := f32 (y * 16) + depth * 3"),
    ("wet-box-full-height", "probe box uses the full height", "let boxH := if height.tdiv 2 > height then height else height.tdiv 2", "let boxH := height"),
    # update water block
    ("update-solid-4x4", "vx==0 SolidCollision probe 4x4", "if solidCollision grid d.position 2 2 then", "if solidCollision grid d.position 4 4 then"),
    ("update-vx0-rotation-0.4", "vx==0 rotation +0.4", "rotation := d.rotation + 0.5, scale := d.scale - 0.01 }", "rotation := d.rotation + 0.4, scale := d.scale - 0.01 }"),
    ("update-wet-2x2", "WetCollision probe 2x2", "wetCollision grid d.position 4 4", "wetCollision grid d.position 2 2"),
    ("update-wet-alpha-18", "wet alpha +18", "alpha := i32 (d.alpha + 20), scale := d.scale - 0.1 }", "alpha := i32 (d.alpha + 18), scale := d.scale - 0.1 }"),
    ("update-wet-scale-0.09", "wet scale -0.09", "alpha := i32 (d.alpha + 20), scale := d.scale - 0.1 }", "alpha := i32 (d.alpha + 20), scale := d.scale - 0.09 }"),
    ("update-alpha-plus-3", "alpha +3 per update", "alpha := i32 (d.alpha + 2), scale := d.scale - 0.005 }", "alpha := i32 (d.alpha + 3), scale := d.scale - 0.005 }"),
    ("update-scale-0.006", "scale -0.006 per update", "alpha := i32 (d.alpha + 2), scale := d.scale - 0.005 }", "alpha := i32 (d.alpha + 2), scale := d.scale - 0.006 }"),
    ("update-alpha-ge-255", "alpha >= 255 kills", "if d.alpha > 255 then d := { d with scale := 0 }", "if d.alpha ≥ 255 then d := { d with scale := 0 }"),
    ("update-vy-cap-5", "velocity.Y cap 5", "if d.velocity.y > 4 then d := { d with velocity := ⟨d.velocity.x, 4⟩ }", "if d.velocity.y > 5 then d := { d with velocity := ⟨d.velocity.x, 5⟩ }"),
    ("update-spin-sign", "no-gravity spin sign swapped", "if d.velocity.x < 0 then d.rotation - 0.2 else d.rotation + 0.2", "if d.velocity.x < 0 then d.rotation + 0.2 else d.rotation - 0.2"),
    ("update-spin-le", "spin test vx <= 0", "if d.velocity.x < 0 then d.rotation - 0.2", "if d.velocity.x ≤ 0 then d.rotation - 0.2"),
    ("update-nograv-scale-0.02", "no-gravity scale +0.02", "d := { d with scale := d.scale + 0.03 }\n    d := { d with velocity := ⟨d.velocity.x * 1.05", "d := { d with scale := d.scale + 0.02 }\n    d := { d with velocity := ⟨d.velocity.x * 1.05"),
    ("update-vx-1.04", "no-gravity vx * 1.04", "⟨d.velocity.x * 1.05, d.velocity.y + 0.15⟩", "⟨d.velocity.x * 1.04, d.velocity.y + 0.15⟩"),
    ("update-vy-0.14", "no-gravity vy + 0.14", "⟨d.velocity.x * 1.05, d.velocity.y + 0.15⟩", "⟨d.velocity.x * 1.05, d.velocity.y + 0.14⟩"),
    ("update-gravity-0.11", "gravity 0.11", "⟨d.velocity.x, d.velocity.y + 0.1⟩", "⟨d.velocity.x, d.velocity.y + 0.11⟩"),
    ("update-no-drag", "common vx * 0.99 removed", "d := { d with velocity := ⟨d.velocity.x * 0.99, d.velocity.y⟩ }\n", ""),
    ("update-rotation-0.4", "rotation += vx * 0.4", "rotation := d.rotation + d.velocity.x * 0.5 }", "rotation := d.rotation + d.velocity.x * 0.4 }"),
    ("update-fadein-grow-0.02", "fadeIn growth 0.02", "    d := { d with scale := d.scale + 0.03 }\n    if d.scale > d.fadeIn", "    d := { d with scale := d.scale + 0.02 }\n    if d.scale > d.fadeIn"),
    ("update-tail-0.93", "no-gravity tail * 0.93", "⟨d.velocity.x * 0.92, d.velocity.y * 0.92⟩", "⟨d.velocity.x * 0.93, d.velocity.y * 0.92⟩"),
    ("update-tail-fade-ignored", "-0.04 regardless of fadeIn", "if d.fadeIn == 0 then d := { d with scale := d.scale - 0.04 }", "d := { d with scale := d.scale - 0.04 }"),
    ("update-bottom-plus-1", "screen-bottom removal one pixel lower", "if d.position.y > c.screenPosition.y + f32 c.screenHeight then", "if d.position.y > c.screenPosition.y + f32 c.screenHeight + 1 then"),
    ("update-dcount-0.5-ignored", "dCount==0.5 decrement removed", "  if count == 0.5 then d := { d with scale := d.scale - 0.001 }\n", ""),
    ("update-least-0.11", "removal threshold 0.11", "let mut least : Float32 := 0.1", "let mut least : Float32 := 0.11"),
    ("update-scale-over-11", "scale > 11 removal", "if d.scale > 10 then d := { d with active := false }", "if d.scale > 11 then d := { d with active := false }"),
    ("update-budget-kept", "slots >= maxDustToDraw kept", "        if i ≥ budget then d := { d with active := false }\n        else\n", "        if false then d := { d with active := false }\n        else\n"),
    ("update-running-ignores-foreign", "running dCount counts only water", "    | none =>\n      if i < budget && occupiedAt state.pool i then running := running + 1", "    | none =>\n      pure ()"),
    ("update-density-kept", "closing dCount not written", "  pool := { pool with density := closingDensity budget }\n", ""),
    ("update-server-runs", "netMode 2 update proceeds", "  if c.netMode == 2 then return { state, wetFlags }\n", ""),
    ("update-flags-dropped", "WetCollision statics not returned", "          flags := f\n", ""),
    ("update-stale-record-clears", "stale inactive record clears shared occupancy",
     "        water := water.push o\n        if i < budget && occupiedAt state.pool i then running := running + 1",
     "        water := water.push o\n        pool := setOccupied pool i false\n        if i < budget && occupiedAt state.pool i then running := running + 1"),
    # colours and drawing
    ("alpha-div-256", "GetAlpha opacity /256", "let opacity := f32 (i32 (255 - d.alpha)) / 255", "let opacity := f32 (i32 (255 - d.alpha)) / 256"),
    ("alpha-channel-half", "GetAlpha alpha channel A - alpha/2", "(i32 (channel light 24 - d.alpha))", "(i32 (channel light 24 - d.alpha / 2))"),
    ("alpha-fullbright-ignored", "fullBright ignored", "if d.fullBright then 0xFFFFFFFF else", "if false then 0xFFFFFFFF else"),
    ("color-mix-254", "GetColor uses 254", "channel d.color shift - (255 - channel newColor shift)", "channel d.color shift - (254 - channel newColor shift)"),
    ("draw-margin-1000", "draw rectangle top margin 1000", "let y0 := i32 (convI4 c.screenPosition.y - 1050)", "let y0 := i32 (convI4 c.screenPosition.y - 1000)"),
    ("draw-box-5", "draw box 5x5", "x0 < i32 (px + 4)", "x0 < i32 (px + 5)"),
    ("draw-no-black-removal", "opaque black kept", "let d := if lit == 0xFF000000 then { d with active := false } else d", "let d := d"),
    ("draw-overlay-always", "overlay drawn even when zero", "    if overlay != 0 then sprites := sprites.push (pose overlay)", "    sprites := sprites.push (pose overlay)"),
    ("draw-tile-plus-3", "light tile from position + 3", "let tx := (d.position.x.toFloat + 4).toInt32.toInt.tdiv 16", "let tx := (d.position.x.toFloat + 3).toInt32.toInt.tdiv 16"),
    ("draw-origin-5", "sprite origin 5", "d.rotation 4 4 d.scale d.scale", "d.rotation 5 4 d.scale d.scale"),
    ("draw-offscreen-kept", "offscreen dust stays active", "    return ({ d with active := false }, #[])", "    return (d, #[])"),
    ("draw-budget-ignored", "draw ignores maxDustToDraw", "    if o.slot < state.pool.drawBudget && o.dust.active then", "    if o.dust.active then"),
]


# Mutants proven semantically equivalent (recorded, never counted as detected or survived).
EQUIVALENT = {
    "birth-min-size-4": "Next(w-4) is Next(1) for the original clamp 5 and Next(0) for clamp 4 at widths <= 4; "
                        "(int)(Sample()*1) and (int)(Sample()*0) are both 0 and both consume exactly one sample; "
                        "widths >= 5 are unchanged. Replaced by the non-equivalent birth-min-size-6.",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run_one(result_dir, corpus, name, description, old, new):
    text = SOURCE.read_text()
    count = text.count(old)
    record = {"name": name, "description": description, "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "equivalence": EQUIVALENT.get(name),
              "sourceSha256": sha(text.encode()), "occurrences": count}
    if count != 1:
        record.update(status="invalid-pattern")
        return record
    mutated = text.replace(old, new)
    tree = result_dir / name
    src = tree / "Lean4Terria/OriginalWaterDust.lean"
    src.parent.mkdir(parents=True)
    src.write_text(mutated)
    record["mutatedSha256"] = sha(mutated.encode())
    out = tree / "build"
    try:
        exe = builder.build(out, "ReplayCapture.lean", replacements={MODULE: src})
    except Exception as e:  # build failures never count
        record.update(status="build-failed", error=str(e))
        return record
    receipt = json.loads((out / "receipt.json").read_text())
    record["executableSha256"] = receipt["executable"]["sha256"]
    record["responseFileSha256"] = receipt["responseFile"]["sha256"]
    record["mutatedModule"] = next(m for m in receipt["modules"] if m["module"] == MODULE)
    p = subprocess.run([str(exe), str(corpus)], cwd=HERE, capture_output=True, text=True, timeout=3600)
    (tree / "replay.log").write_text(p.stdout + p.stderr)
    total = [l for l in p.stdout.splitlines() if l.startswith("TOTAL")]
    first = [l for l in p.stderr.splitlines() if l.startswith("MISMATCH")][:3]
    status = "detected" if p.returncode != 0 else ("equivalent" if name in EQUIVALENT else "SURVIVED")
    record.update(status=status, exitCode=p.returncode,
                  total=total[0] if total else None, firstMismatches=[m[:400] for m in first],
                  runtimeError=None if total else (p.stderr[-600:] or None))
    return record


def main():
    result_name, corpus = sys.argv[1], Path(sys.argv[2]).resolve()
    jobs = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    only = sys.argv[4] if len(sys.argv) > 4 else None
    result_dir = HERE / "controls" / result_name
    result_dir.mkdir(parents=True, exist_ok=False)
    mutants = [m for m in MUTANTS if not only or only in m[0]]
    names = [m[0] for m in MUTANTS]
    assert len(names) == len(set(names)), "duplicate mutant names"
    log = HERE / "negative-attempts.ndjson"
    results = []
    with ThreadPoolExecutor(jobs) as pool:
        for record in pool.map(lambda m: run_one(result_dir, corpus, *m), mutants):
            record["run"] = result_name
            results.append(record)
            with log.open("a") as f:
                f.write(json.dumps(record) + "\n")
            print(record["status"], record["name"], record.get("total") or record.get("error", "")[:120], flush=True)
    summary = {s: sum(r["status"] == s for r in results) for s in sorted({r["status"] for r in results})}
    (result_dir / "results.json").write_text(json.dumps({"corpus": str(corpus), "corpusSha256": sha(corpus.read_bytes()),
                                                         "summary": summary, "results": results}, indent=2) + "\n")
    print(summary)


if __name__ == "__main__":
    main()
