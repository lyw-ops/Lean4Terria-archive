#!/usr/bin/env python3
"""Negative controls: each mutant changes one branch of Lean4Terria/OriginalHammerForeground.lean (a copy under
lean/mutants/<name>/), is compiled into its own LEAN_PATH overlay and replayed against the same vanilla traces.
A control passes when the replay reports mismatches. usage: mutate.py [name ...] -> ../mutation-results.txt"""
import os, sys, subprocess, shutil, re
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "../../../.."))
SRC = open(os.path.join(REPO, "Lean4Terria/OriginalHammerForeground.lean")).read()
MUT = {
    # shape branch: platforms ignore the stair / right-wall direction rule
    "platform-direction": ("    let (a, b) := if diag || (solidTile terrain (x + 1) y && !solidTile terrain (x - 1) y) then (2, 1) else (1, 2)",
                           "    let (a, b) := if false && (diag || (solidTile terrain (x + 1) y && !solidTile terrain (x - 1) y)) then (2, 1) else (1, 2)"),
    # shape branch: blocks never take the downward cycle (solid above, open below)
    "block-down-cycle": ("    let down := solidTile terrain x (y - 1) && !solidTile terrain x (y + 1)", "    let down := false"),
    # shape branch: a half block re-pounds to full instead of starting the slope cycle
    "half-to-full": ("  if (isHalf t || slopeOf t != 0) && !Tables.solidTop id then", "  if (slopeOf t != 0) && !Tables.solidTop id then"),
    # target priority: the pound gate ignores poundRelease, so a hold keeps shaping the tile instead of the wall
    "foreground-always": ("  if !(← get).poundRelease then return true\n  let t ← tile x y", "  let t ← tile x y"),
    # target priority: TryHittingWall no longer skips an active target cell while armed
    "wall-skip-gate": ("  if active t && cell == target && (t.id.any Tables.hammerTarget || (← get).poundRelease) then return none",
                       "  if active t && cell == target && t.id.any Tables.hammerTarget then return none"),
    # target priority: a successful pound leaves the wall path open, so a tap also hits the wall behind
    "pound-keeps-wall-open": ("  shapeStep x y\n  modify fun s => { s with poundRelease := false }\n  return false",
                              "  shapeStep x y\n  modify fun s => { s with poundRelease := false }\n  return true"),
    # re-arm before the reach check (vanilla re-arms only in reach)
    "rearm-out-of-reach": ("    if !inToolRange body target 5 3 tool.tileBoost then return none",
                           "    if !inToolRange body target 5 3 tool.tileBoost then\n      if !input.held then modify fun s => { s with poundRelease := true }\n      return none"),
    # HitTile: ClearMiningCacheAt honours its type argument (vanilla passes the constant 1)
    "cache-type": ("  if let some slot ← scan x y 1 then", "  if let some slot ← scan x y _type then"),
    # framing: the centre keeps its frame number (no genRand re-roll)
    "no-frame-reroll": ("    else if resetFrame && !Tables.frameImportant id && id != 49 && id != 80 then", "    else if false then"),
    # player push removed
    "no-push": ("  if !touches s.body x y then return", "  if true then return"),
}
TRACES = sorted(os.path.join(HERE, "../native/work", f) for f in os.listdir(os.path.join(HERE, "../native/work")) if f.startswith("fg_") and f.endswith(".json") and f != "fg_tables.json")
want = sys.argv[1:] or list(MUT)
out = []
for name in want:
    old, new = MUT[name]
    assert SRC.count(old) == 1, name
    root = os.path.join(HERE, "mutants", name); shutil.rmtree(root, ignore_errors=True)
    os.makedirs(os.path.join(root, "src/Lean4Terria")); os.makedirs(os.path.join(root, "build/Lean4Terria"))
    open(os.path.join(root, "src/Lean4Terria/OriginalHammerForeground.lean"), "w").write(SRC.replace(old, new))
    for f in os.listdir(os.path.join(HERE, "build/Lean4Terria")):
        if f != "OriginalHammerForeground.olean":
            os.symlink(os.path.join(HERE, "build/Lean4Terria", f), os.path.join(root, "build/Lean4Terria", f))
    env = dict(os.environ, LEAN_PATH=os.path.join(root, "build"))
    subprocess.run(["lean", "--root=.", "-o", os.path.join(root, "build/Lean4Terria/OriginalHammerForeground.olean"),
                    "Lean4Terria/OriginalHammerForeground.lean"], cwd=os.path.join(root, "src"), env=env, check=True)
    r = subprocess.run(["lean", "--run", os.path.join(HERE, "HammerReplay.lean"), "--quiet"] + TRACES, cwd=HERE, env=env, capture_output=True, text=True)
    lines = r.stdout.splitlines()
    fails = [l for l in lines if l.startswith("FAIL")]
    first = next((l for l in lines if l.startswith("MISMATCH")), "")
    verdict = "caught" if r.returncode != 0 and fails else "MISSED"
    out.append("== %s: %s, %s" % (name, verdict, lines[-1] if lines else r.stderr[-300:]))
    out += ["   " + l for l in fails]
    out.append("   first: " + first[:400])
    print("\n".join(out[-(len(fails) + 2):]), flush=True)
open(os.path.join(HERE, "../mutation-results.txt"), "w").write("\n".join(out) + "\n")
