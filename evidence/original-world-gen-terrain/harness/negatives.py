"""Compiled negative controls: each mutant is a textual edit of the formal OriginalWorldGenTerrain source, built with
build.py (--engine) into its own directory and replayed on the shipped-Mono arm64 corpus.
detected = replay exit 1; survived = exit 0; buildfailure = no executable. Every result (and log) kept.

    python3 -I negatives.py RUN_DIR CORPUS [CORPUS ...]   (detected = any corpus mismatches)
"""
import json, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = Path('~/Documents/ChatGPT/Lean4Terria')
SRC = (REPO / 'Lean4Terria/OriginalWorldGenTerrain.lean').read_text()

M = {
 'tr-drunk-strength-scale': ('strength := strength * (1 + Float.ofInt n.toInt * 0.01)\n      let (n2, r3) ← nextRange r2 (-80) 81', 'strength := strength * (1 + Float.ofInt n.toInt * 0.015)\n      let (n2, r3) ← nextRange r2 (-80) 81'),
 'tr-getgood-steps-not-added': ('      steps := steps + n2\n', ''),
 'tr-speed-override-and': ('  if a.speedX != 0 || a.speedY != 0 then', '  if a.speedX != 0 && a.speedY != 0 then'),
 'tr-num3-roll-5': ('    let (n, r4) ← nextMax r 4\n    r := r4\n    if n == 0 then\n      if env.drunkWorldGen', '    let (n, r4) ← nextMax r 5\n    r := r4\n    if n == 0 then\n      if env.drunkWorldGen'),
 'tr-bees-num3-3': ('      num3 := 2\n      decided := true', '      num3 := 3\n      decided := true'),
 'tr-tenth-reset-removed': ('&& py < gv.worldSurface then num3 := 0', '&& py < gv.worldSurface then num3 := num3'),
 'tr-bounds-x0-zero': ('    if x0 < 1 then x0 := 1\n', '    if x0 < 0 then x0 := 0\n'),
 'tr-beach-reset-removed': ('let num3 := if k < b.env.beachDistance + 50 || !(k < maxX - b.env.beachDistance - 50) then 0 else num3', 'let num3 := num3'),
 'tr-distance-factor': ('within r k l b.px b.py b.strength 0.5 0.015', 'within r k l b.px b.py b.strength 0.45 0.015'),
 'tr-frameimportant-ignores-cut': ('        return !(← flag "tileCut" sets.tileCut tile.type.toNat)', '        return true'),
 'tr-ignore-type-removed': ('  if a.ignoreTileType ≥ 0 && tile.active && tile.type.toNat.toInt32 == a.ignoreTileType then return (w, r)\n', ''),
 'tr-negative-sand-cleared': ('    if t.active && t.type == 53 then return (w, r)\n', ''),
 'tr-liquid-lava-ge': ('      else if l > gv.lavaLine then', '      else if l ≥ gv.lavaLine then'),
 'tr-ocean-depths-inverted': ('  if Float.ofInt y.toInt > oceanLevel gv then false', '  if !(Float.ofInt y.toInt > oceanLevel gv) then false'),
 'tr-overRide-stone-ignored': ('    keep := if ← flag "tileStone" sets.tileStone ty.toInt then tile.type != 1 else false', '    keep := false'),
 'tr-canBeCleared-ignored': ('    if !(← canBeClearedDuringGeneration c env sets tile.type.toNat.toInt32 k l false) then keep := true\n', ''),
 'tr-keep-147-dropped': ('t == 45 || t == 147 || t == 189', 't == 45 || t == 189'),
 'tr-sand-40-dropped': ('      if ty == 40 then keep := true\n', ''),
 'tr-ore-inverted': ('      keep := !(← flag "Ore" sets.ore ty.toInt)', '      keep := (← flag "Ore" sets.ore ty.toInt)'),
 'tr-clearSlope-never': ('    if clearSlope then tile := tile.clearSlope\n', ''),
 'tr-addTile-keeps-liquid': ('    tile := ({ tile.setActive true with liquid := 0 }).setLava false', '    tile := tile.setActive true'),
 'tr-noYChange-wall-removed': ('  if a.noYChange && Float.ofInt l.toInt < gv.worldSurface && ty != 59 then tile := { tile with wall := 2 }\n', ''),
 'tr-jungle-water-kept': ('  if ty == 59 && l > gv.waterLine && tile.liquid > 0 then', '  if false then'),
 'tr-chain-threshold-350': ('[50, 100, 150, 200, 250, 300, 400, 500', '[50, 100, 150, 200, 250, 300, 350, 500'),
 'tr-vx-clamp-1_5': ('    if vx > 1 then vx := 1\n', '    if vx > 1.5 then vx := 1.5\n'),
 'tr-jungle-vy-0_6': ('      if vy > 0.5 then vy := 0.5\n', '      if vy > 0.6 then vy := 0.6\n'),
 'tr-mudwall-15-64-swapped': ('            (w, r) ← placeWall c w r k l 15\n', '            (w, r) ← placeWall c w r k l 64\n'),
 'tr-wall-368-as-178': ('if ins3 then (w, r) ← placeWall c w r k l 180', 'if ins3 then (w, r) ← placeWall c w r k l 178'),
 'pw-bounds-x0': ('  if x ≤ 1 || y ≤ 1 || x ≥ w.maxTilesX - 2', '  if x ≤ 0 || y ≤ 1 || x ≥ w.maxTilesX - 2'),
 'wf-wall21-extra-roll-removed': ('    if t.wall == 21 then\n      let (m, r3) ← nextMax r 2', '    if false then\n      let (m, r3) ← nextMax r 2'),
 'wf-center-lookup-removed': ('  if num == 15 then num := num + (← at2 "centerWallFrameLookup" tb.center (i % 3) (j % 3))\n', ''),
 'te-ws-factor': ('  ws := ws * (Float.ofInt n.toInt * 0.005)', '  ws := ws * (Float.ofInt n.toInt * 0.0051)'),
 'te-feature-count-41': ('      let (c, r5) ← nextRange r4 5 40', '      let (c, r5) ← nextRange r4 5 41'),
 'te-center-band-047': ('    if fx > fX * 0.48 && fx < fX * 0.52 then feature := 0', '    if fx > fX * 0.47 && fx < fX * 0.52 then feature := 0'),
 'te-offset-tables-swapped': ('    alt := n == 0', '    alt := n != 0'),
 'te-small-world-bonus-removed': ('    if maxX ≤ 4200 then lo := lo + 0.02\n', ''),
 'te-fill-stone-le': ('    let ty : UInt16 := if Float.ofInt y.toInt < rl then 0 else 1', '    let ty : UInt16 := if Float.ofInt y.toInt ≤ rl then 0 else 1'),
 'te-retarget-skipped': ('          (w, hist) ← retargetSurfaceHistory w hist x cap\n', '          pure ()\n'),
 'te-rock-step-5': ('  let step := Float.ofInt ((← convI4 ((mainRl0 - mainWs) / 6)) * 6).toInt', '  let step := Float.ofInt ((← convI4 ((mainRl0 - mainWs) / 5)) * 5).toInt'),
 'te-gap-21': ('    if gap < 20 then gap := 20', '    if gap < 21 then gap := 21'),
}

run = Path(sys.argv[1]).resolve(); corpora = [Path(c).resolve() for c in sys.argv[2:]]
run.mkdir(exist_ok=False)
results = []
for name, (old, new) in M.items():
    n = SRC.count(old)
    if n != 1:
        results.append({'name': name, 'status': 'invalid-mutation', 'occurrences': n}); print(name, 'invalid', n, flush=True); continue
    src = run / f'{name}.lean'
    src.write_text(SRC.replace(old, new))
    t = time.time()
    b = subprocess.run([sys.executable, '-I', str(HERE / 'build.py'), str(run / name), str(HERE / 'ReplayTerrain.lean'), '--engine', str(src)], capture_output=True, text=True)
    exe = run / name / 'replay'
    if b.returncode or not exe.exists():
        status, tail = 'buildfailure', (b.stdout + b.stderr)[-400:]
    else:
        codes, logs = [], []
        for corpus in corpora:
            try:
                r = subprocess.run([str(exe), str(corpus)], capture_output=True, text=True, timeout=3600)
                codes.append(r.returncode); logs.append(r.stdout + r.stderr)
            except subprocess.TimeoutExpired:
                codes.append('timeout'); logs.append('timeout')
        (run / f'{name}.replay.log').write_text('\n=====\n'.join(logs))
        status = 'detected' if 1 in codes else ('SURVIVED' if all(c == 0 for c in codes) else f'other{codes}')
        tail = ' / '.join(l.strip().splitlines()[-1] if l.strip() else '' for l in logs)
    rec = {'name': name, 'status': status, 'mutantSourceSha256': __import__('hashlib').sha256(src.read_bytes()).hexdigest(), 'seconds': round(time.time() - t, 1), 'summary': tail}
    results.append(rec); print(json.dumps(rec), flush=True)
(run / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
print('detected', sum(r['status'] == 'detected' for r in results), 'of', len(results))
