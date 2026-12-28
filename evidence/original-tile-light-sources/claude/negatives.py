"""Compiled, linked negative controls: each mutant is a physical copy of ONE owned source with one textual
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

M = "Lean4Terria.OriginalTileLightSources"
B = "Lean4Terria.OriginalTileLightSources.Basic"
A = "Lean4Terria.OriginalTileLightSources.Arms"
MUTANTS = [  # (name, family, module, old, new, occurrence: "unique" | "first")
 ("torch-frame-divisor", "frame", M, "torchColor c (fy / 22)", "torchColor c (fy / 18)", "unique"),
 ("lamp-index-offset", "frame", M, "Arms.lampArmsDefault (fy / 54 - 1)", "Arms.lampArmsDefault (fy / 54)", "unique"),
 ("chandelier-drop-column", "frame", M, "(fy / 54 + 37 * (fx / 108) - 7)", "(fy / 54 - 7)", "unique"),
 ("lantern-index-shift", "frame", M, "Arms.lanternArmsDefault (fy / 36)", "Arms.lanternArmsDefault (fy / 36 + 1)", "unique"),
 ("arms-table-one-ulp", "frame", A, ".paintedOr (f32 0x3EBD70A4", ".paintedOr (f32 0x3EBD70A5", "first"),
 ("torch-literal-1.35", "frame", B, ".constant 0.75 1.3499999 1.5", ".constant 0.75 1.35 1.5", "unique"),
 ("mushroom-349-gate", "frame", M, "tile.type == 349 && fx < 36", "tile.type == 349 && fx < 18", "unique"),
 ("no-tileLighted-gate", "frame", M, "if ← lookupBool c.tileLighted tile.type.toNat then tileSwitch", "if true then tileSwitch", "unique"),
 ("liquid-dry-threshold", "liquid", M, "if tile.liquid == 0 then light", "if tile.liquid <= 1 then light", "unique"),
 ("liquid-shimmer-mult", "liquid", M, "v2 * 0.25", "v2 * 0.26", "unique"),
 ("surface-liquid-threshold", "liquid", M, "      if tile.liquid < 200 then", "      if tile.liquid <= 200 then", "unique"),
 ("surface-wall73", "altitude", M, "tile.wall == 73 || tile.wall == 227", "tile.wall == 227", "unique"),
 ("surface-no-darken", "altitude", M, "let d : Float32 := 1 - c.shimmerDarken", "let d : Float32 := 1", "unique"),
 ("altitude-surface-boundary", "altitude", M, "if y <= surface then do", "if y < surface then do", "unique"),
 ("altitude-hell-boundary", "altitude", M, "else if y > c.underworldLayer then liftFault", "else if y >= c.underworldLayer then liftFault", "unique"),
 ("hell-neighbour-order", "altitude", M,
  "  if (← grid.get! x (y - 1)).liquid != 0 then return false\n  if (← grid.get! x (y + 1)).liquid != 0 then return false",
  "  if (← grid.get! x (y + 1)).liquid != 0 then return false\n  if (← grid.get! x (y - 1)).liquid != 0 then return false", "unique"),
 ("tile-paint-divisor", "paint", M, "{ L with r := col.r.toFloat32 / 255,", "{ L with r := col.r.toFloat32 / 765,", "unique"),
 ("wall-paint-divisor", "paint", M, "(col.r.toFloat32 / 765)", "(col.r.toFloat32 / 255)", "unique"),
 ("shimmer-wave-divisor", "shimmer", B, "(worldPositionX + worldPositionY / 6) / 10", "(worldPositionX + worldPositionY / 5) / 10", "unique"),
 ("hsl-round-away-from-zero", "shimmer", B, "def roundHalfEven (x : Float) : Float :=\n", "def roundHalfEven (x : Float) : Float := x.round\ndef roundHalfEvenUnused (x : Float) : Float :=\n", "unique"),
 ("demon-blend-double", "float", M, "pure { L with r := ka * d + kb * (kc - d), g",
  "pure { L with r := (ka.toFloat * d.toFloat + kb.toFloat * (kc.toFloat - d.toFloat)).toFloat32, g", "unique"),
 ("demon-blend-assoc", "float", M, "kb * (kc - d)", "kb * kc - d", "unique"),
 ("raise-le", "float", M, "if cur < v then v else cur", "if cur <= v then v else cur", "unique"),
 ("crimson-range", "random", M, "rnd.nextRange (-5) 6", "rnd.nextRange (-5) 5", "unique"),
 ("gem-wrong-draw", "random", M, "L.b * (n3.toFloat32 * 0.001)", "L.b * (n1.toFloat32 * 0.001)", "unique"),
 ("wall137-range", "random", M, "let (n, rnd') := rnd.nextRange 0 50", "let (n, rnd') := rnd.nextRange 0 49", "unique"),
 ("surface-rand-not-advanced", "random", M, "          rand := { rand with state := some s }\n", "", "unique"),
 ("solidtile3-direction", "random", M, "solidTile3 c grid x (y - 1)", "solidTile3 c grid x (y + 1)", "unique"),
 ("cage-no-zero-check", "fault", M, "  if b == 0 then throw .divideByZero\n  else if", "  if", "unique"),
 ("wall33-no-block", "fault", M, "| 33 =>   -- IL_0132\n    if !(← lightIsBlocked c tile) then L", "| 33 =>   -- IL_0132\n    if true then L", "unique"),
 ("getTileLight-drop-rand-on-fault", "random", M, "  let (result, rand) := body.run.run rand\n  { result, rand }",
  "  let (result, rand') := body.run.run rand\n  { result, rand := match result with | .ok _ => rand' | .error _ => rand }", "unique"),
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
            exe = build(mdir / "build", "ReplaySources.lean", {module: str(mutated)})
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
