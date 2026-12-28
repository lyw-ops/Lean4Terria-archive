"""OriginalPlayerArmorDraw compiled, linked negative controls (adapted from ../original-tile-light-sources/claude/negatives.py): each mutant is a physical copy of ONE owned source with one textual
change, built with build.py --override into its own directory, linked with the unchanged replay driver,
and run on the native corpora. Classification: detected (replay reports failures), survived (0 failures),
build-failed. Nothing is deleted; results append to negatives.ndjson.

    python3 -I negatives.py RUN_NAME CORPUS [CORPUS ...]
"""
import hashlib, json, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import build, REPO

M = "Lean4Terria.OriginalPlayerArmorDraw"
B = "Lean4Terria.OriginalPlayerArmorDraw.Basic"
T = "Lean4Terria.OriginalPlayerArmorDraw.Tables"
MUTANTS = [  # (name, family, module, old, new, occurrence)
 ("vanity-armor-priority-swapped", "selection", M, "let head ← pick 10 0 (·.headSlot)", "let head ← pick 0 10 (·.headSlot)", "unique"),
 ("loadout-share-ignores-favorite", "selection", M, "if !it.isAir && it.favorited then", "if !it.isAir then", "unique"),
 ("setmatch-robe-legs", "selection", M, "| 15 => (88, true)", "| 15 => (89, true)", "unique"),
 ("setmatch-female-legs", "selection", M, "| 146 => if male then 146 else 147", "| 146 => if male then 146 else 146", "unique"),
 ("bare-legs-drop-legPosition", "offset", M, "let pos := (← anchor c d p p.legFrame) + p.legPosition + d.legVect", "let pos := (← anchor c d p p.legFrame) + d.legVect", "unique"),
 ("anchor-y-plus-one", "offset", M, "pure ⟨(x + adj).toFloat32, y.toFloat32⟩", "pure ⟨(x + adj).toFloat32, y.toFloat32 + 1⟩", "unique"),
 ("facing-effect-swapped", "flip", M, "(if p.direction == 1 then 0 else 1, 0)", "(if p.direction == 1 then 1 else 0, 0)", "unique"),
 ("headVect-factor", "offset", M, "let headVect : Vector2 := ⟨lw * 0.5, lh * 0.4⟩", "let headVect : Vector2 := ⟨lw * 0.5, lh * 0.5⟩", "unique"),
 ("composite-female-row-shift", "frame", M, "let rowShift : Int32 := if ← c.male p then 0 else 2", "let rowShift : Int32 := if ← c.male p then 2 else 0", "unique"),
 ("composite-frame5-column", "frame", M, "if frame == 5 then 1 else 0", "if frame == 4 then 1 else 0", "unique"),
 ("composite-headgear-offset-sign", "offset", M, "let v0 := base + off.scale (-sign).toFloat32", "let v0 := base + off.scale sign.toFloat32", "unique"),
 ("hair-front-frame-26", "frame", M, "else if backHairDraw then { r with h := 26 } else r", "else if backHairDraw then { r with h := 28 } else r", "unique"),
 ("hatHair-table-entry", "selection", T, ", 2, ", ", 1, ", "first"),
 ("immune-alpha-shadow", "tint", M, "  if shadow > 0 then a := a * (1 - shadow)\n  if p.shimmerTransparency > 0 then\n", "  if shadow > 0 then a := a * (1 - shadow * 0.5)\n  if p.shimmerTransparency > 0 then\n", "unique"),
 ("armor-light-sample-double-y", "tint", M, "getColorClamped c tx (← tileYInt position p.height k) Color.white", "getColorClamped c tx (← tileYDouble position p.height k) Color.white", "unique"),
 ("hair-light-gameMenu", "tint", M, "  if c.gameMenu then return Color.white\n  let v := c.light x y\n  let s", "  if c.gameMenu then return Color.transparent\n  let v := c.light x y\n  let s", "unique"),
 ("helmet-skin-colour", "tint", M, "if skin then (d.colorHead, d.skinDyePacked)", "if skin then (d.colorArmorHead, d.skinDyePacked)", "unique"),
 ("hair-dye-packed-head0", "tint", M, "if p.head == 0 && p.hairDye == 0 then 1 + 1000", "if p.head == 0 && p.hairDye == 0 then 0 + 1000", "unique"),
 ("eyelid-frame-rows", "frame", M, "let fh := th / 3", "let fh := th / 4", "unique"),
 ("helmet-src-height", "frame", M, "if p.gravDir == 1 then ({ p.bodyFrame with h := p.bodyFrame.h - 4 }, d.headVect)", "if p.gravDir == 1 then ({ p.bodyFrame with h := p.bodyFrame.h - 2 }, d.headVect)", "unique"),
 ("old-torso-gender-texture", "selection", M, "let tex := if male then Tex.armorBody p.body else Tex.femaleBody p.body", "let tex := if male then Tex.femaleBody p.body else Tex.armorBody p.body", "unique"),
 ("shadow-transparency-threshold", "tint", M, "    if shadow > 0 then (Color.transparent,", "    if shadow > 0.5 then (Color.transparent,", "unique"),
 ("bare-composite-order", "order", M, "    out := out.push (dd (.players d.skinVar 4) v0 (some d.compBackShoulderFrame) d.colorUnderShirt p.bodyRotation d.bodyVect d.playerEffect)\n    out := out.push (dd (.players d.skinVar 6) v0 (some d.compBackShoulderFrame) d.colorShirt p.bodyRotation d.bodyVect d.playerEffect)",
  "    out := out.push (dd (.players d.skinVar 6) v0 (some d.compBackShoulderFrame) d.colorShirt p.bodyRotation d.bodyVect d.playerEffect)\n    out := out.push (dd (.players d.skinVar 4) v0 (some d.compBackShoulderFrame) d.colorUnderShirt p.bodyRotation d.bodyVect d.playerEffect)", "unique"),
 ("legs-offset-dropped", "offset", M, "let pos := d.legsOffset + (← anchor c d p p.legFrame) + p.legPosition + d.legVect", "let pos := (← anchor c d p p.legFrame) + p.legPosition + d.legVect", "unique"),
]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    run_name, corpora = sys.argv[1], [Path(c).resolve() for c in sys.argv[2:]]
    root = HERE / run_name
    root.mkdir(exist_ok=False)
    log = (HERE / "negatives.ndjson").open("a")
    only = set(filter(None, (Path(HERE / "negatives-only.txt").read_text().split() if (HERE / "negatives-only.txt").exists() else [])))
    for name, family, module, old, new, occ in MUTANTS:
        if only and name not in only:
            continue
        formal = REPO / (module.replace(".", "/") + ".lean")
        text = formal.read_text()
        n = text.count(old)
        if n == 0 or (occ == "unique" and n != 1):
            rec = {"name": name, "status": "mutation-not-applicable", "occurrences": n}
            log.write(json.dumps(rec) + "\n"); log.flush(); print(rec); continue
        mdir = root / name
        mdir.mkdir()
        mutated = mdir / formal.name
        mutated.write_text(text.replace(old, new, 1))
        rec = {"name": name, "family": family, "module": module, "formalSha256": sha(formal),
               "mutantSourceSha256": sha(mutated), "old": old, "new": new, "time": time.time()}
        try:
            exe = build(mdir / "build", "ReplayArmor.lean", {module: str(mutated)})
            rec["executableSha256"] = sha(exe)
        except Exception as e:
            rec["status"] = "build-failed"; rec["error"] = str(e)
            log.write(json.dumps(rec) + "\n"); log.flush(); print(name, "build-failed"); continue
        results = []
        for c in corpora:
            out = mdir / ("replay-" + c.parent.name + ".txt")
            p = subprocess.run([str(exe), str(c), "3"], capture_output=True, text=True, timeout=1800)
            out.write_text(p.stdout + p.stderr)
            total = [l for l in p.stdout.splitlines() if l.startswith("TOTAL")]
            results.append({"corpus": str(c), "exit": p.returncode, "total": total[0] if total else None,
                            "outputSha256": sha(out)})
        rec["runs"] = results
        rec["status"] = "detected" if any(r["exit"] != 0 for r in results) else "survived"
        log.write(json.dumps(rec) + "\n"); log.flush()
        print(name, rec["status"], [r["total"] for r in results])


if __name__ == "__main__":
    main()
