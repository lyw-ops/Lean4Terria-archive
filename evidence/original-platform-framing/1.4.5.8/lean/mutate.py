#!/usr/bin/env python3
"""Negative controls: each mutant changes one branch of Lean4Terria/OriginalPlatformFraming.lean (a copy under
lean/mutants/<name>/), is compiled into its own LEAN_PATH overlay and replayed against the same vanilla data.
A control is caught when the replay reports mismatches. usage: mutate.py [name ...] -> ../mutation-results.txt"""
import os, sys, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "../../../.."))
SRC = open(os.path.join(REPO, "Lean4Terria/OriginalPlatformFraming.lean")).read()
MUT = {
    # culling: echo coating ignored
    "ignore-cull": ("  let d (o : Cell) := !showInvisible && o.invisible != c.invisible", "  let d (_o : Cell) := false"),
    # left/right: any platform type no longer counts as the centre's type
    "exact-side-type": ("else if isPlatform o.type then type else o.type", "else o.type"),
    # half rule: a half platform keeps other solids beside it
    "half-keeps-solids": ("  if left != -1 && left != t && c.half then left := -1\n", ""),
    # diagonal fill: an up-left slope-1 platform no longer fills an empty left side
    "no-upleft-fill": ("  if left == -1 && n.upLeft.active && n.upLeft.type == type && n.upLeft.slope == 1 && !k.upLeft then left := t\n", ""),
    # slope 1: the down-right test looks for slope 1 instead of 2
    "slope1-below-swap": ("(!isPlatform n.downRight.type || n.downRight.slope == 2 || k.downRight)", "(!isPlatform n.downRight.type || n.downRight.slope == 1 || k.downRight)"),
    # slope 2: a half platform on the left still gives 450
    "slope2-left-half": ("    if isPlatform n.left.type && n.left.slope == 0 && !n.left.half && !k.left then return 450", "    if isPlatform n.left.type && n.left.slope == 0 && !k.left then return 450"),
    # ForbidsSloping above ignored
    "no-forbids": ("  let forbids := forbidsSloping n.up.type", "  let forbids := false"),
    # flat table: 54 and 72 swapped
    "swap-54-72": ("  if left != t && right == t then return 54\n  if left == t && right != t then return 72", "  if left != t && right == t then return 72\n  if left == t && right != t then return 54"),
    # frame row reset to 0 instead of kept (style lost)
    "style-reset": ("  return (frameX c n showInvisible, (tile.frame.map (·.2)).getD 0)", "  return (frameX c n showInvisible, 0)"),
    # refresh: only the edited cell is re-framed
    "centre-only-refresh": ("      terrain := framePlatform terrain (x + dx) (y + dy) showInvisible", "      if dx == 0 && dy == 0 then terrain := framePlatform terrain (x + dx) (y + dy) showInvisible"),
    # refresh order reversed (rows first, bottom-right to top-left): expected equivalent
    "reverse-order": ("  for dx in [(-1 : Int), 0, 1] do\n    for dy in [(-1 : Int), 0, 1] do\n      terrain := framePlatform",
                      "  for dy in [(1 : Int), 0, -1] do\n    for dx in [(1 : Int), 0, -1] do\n      terrain := framePlatform"),
    # gem stones keep their own type instead of 1: expected equivalent (both are other solids)
    "stone-own-type": ("if stoneTypes.contains o.type then 1 else ", ""),
}
# slope1-below-swap edits a clause vanilla never reaches: the else branch needs the down-right cell inactive (type 0,
# never a platform) or culled, and both make the clause false. reverse-order: frames read shapes only. stone-own-type:
# 1 and the gem type are both "other solid".
EQUIVALENT = {"reverse-order", "stone-own-type", "slope1-below-swap"}
want = sys.argv[1:] or list(MUT)
out = []
for name in want:
    old, new = MUT[name]
    assert SRC.count(old) == 1, name
    root = os.path.join(HERE, "mutants", name); shutil.rmtree(root, ignore_errors=True)
    os.makedirs(os.path.join(root, "src/Lean4Terria")); os.makedirs(os.path.join(root, "build/Lean4Terria"))
    open(os.path.join(root, "src/Lean4Terria/OriginalPlatformFraming.lean"), "w").write(SRC.replace(old, new))
    for f in os.listdir(os.path.join(HERE, "build/Lean4Terria")):
        if f != "OriginalPlatformFraming.olean":
            os.symlink(os.path.join(HERE, "build/Lean4Terria", f), os.path.join(root, "build/Lean4Terria", f))
    env = dict(os.environ, LEAN_PATH=os.path.join(root, "build"))
    subprocess.run(["lean", "--root=.", "-o", os.path.join(root, "build/Lean4Terria/OriginalPlatformFraming.olean"),
                    "Lean4Terria/OriginalPlatformFraming.lean"], cwd=os.path.join(root, "src"), env=env, check=True, capture_output=True)
    r = subprocess.run(["lean", "--run", os.path.join(HERE, "PlatformReplay.lean"), os.path.join(HERE, "../native/work")], cwd=HERE, env=env, capture_output=True, text=True)
    lines = r.stdout.splitlines()
    fails = [l for l in lines if l.startswith("FAIL")]
    first = next((l for l in lines if l.startswith("MISMATCH")), "")
    caught = r.returncode != 0 and bool(fails)
    verdict = ("caught" if caught else "not caught") + (" (expected equivalent)" if name in EQUIVALENT else "")
    out.append("== %s: %s" % (name, verdict))
    out += ["   " + l for l in fails]
    out.append("   first: " + first[:300])
    print("\n".join(out[-(len(fails) + 2):]), flush=True)
shutil.rmtree(os.path.join(HERE, "mutants"), ignore_errors=True)
open(os.path.join(HERE, "../mutation-results.txt"), "w").write("\n".join(out) + "\n")
