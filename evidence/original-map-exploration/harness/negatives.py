"""Compiled negative controls: each mutant is a textual edit of the formal OriginalMapExploration source, built with
build.py (--engine) into its own directory and replayed on the shipped-Mono arm64 corpus.
detected = replay exit 1; survived = exit 0; buildfailure = no executable. Every result (and log) kept.

    python3 -I negatives.py RUN_DIR CORPUS
"""
import json, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = Path('~/Documents/ChatGPT/Lean4Terria')
SRC = (REPO / 'Lean4Terria/OriginalMapExploration.lean').read_text()

M = {
 'create-not-marked-changed': ('def create (type : UInt16) (light color : UInt8) : MapTile := ⟨type, light, color ||| 128⟩', 'def create (type : UInt16) (light color : UInt8) : MapTile := ⟨type, light, color⟩'),
 'equals-compares-raw-extra': ('def equals (a b : MapTile) : Bool := a.light == b.light && a.type == b.type && a.color == b.color', 'def equals (a b : MapTile) : Bool := a.light == b.light && a.type == b.type && a.extraData == b.extraData'),
 'updatelighting-no-max': ('createMapTile c env lk map x y (max old.light light) 0', 'createMapTile c env lk map x y light 0'),
 'updatelighting-zero-gate-new-only': ('  if light == 0 && old.light == 0 then return (false, map)', '  if light == 0 then return (false, map)'),
 'updatelighting-stores-equal': ('  if t.equals old then return (false, map)\n  return (true, ← map.set x y t)', '  return (true, ← map.set x y t)'),
 'queue-ignores-light': ('  if t.light == 0 || t.updateQueued then return (false, map)', '  if t.updateQueued then return (false, map)'),
 'updatetype-queued-bit-kept-on-false': ('  let t := t.setUpdateQueued false\n  let map ← map.set x y t\n  if t.light == 0 then return (false, map)', '  if t.light == 0 then return (false, map)\n  let t := t.setUpdateQueued false\n  let map ← map.set x y t'),
 'updatetype-no-section-check': ('  if !(← tileLoaded sec x y) then return (false, map)\n', ''),
 'updatetype-background-not-passed': ('(if bg then t.type.toNat.toInt32 else 0)', '0'),
 'consume-clears-queued': ('  map.set x y (t.setIsChanged false)', '  map.set x y (t.setUpdateQueued false)'),
 'update-conditional': ('  let t ← createMapTile c env lk map x y light 0\n  map.set x y t', '  let t ← createMapTile c env lk map x y light 0\n  if t.equals (← map.get x y) then return map\n  map.set x y t'),
 'revealed-ge-zero': ('  return (← map.get x y).light > 0', '  return (← map.get x y).light ≥ 0'),
 'tile-fullbright-ignored': ('  if tile.fullbrightBlock && !invisible then r := { r with newLight := 255 }\n', ''),
 'tile-invisible-kept': ('  if invisible then return { r with baseType := 0 }\n', ''),
 'tile-platform-864-kept': ('      if tile.frameY.toInt32 == 864 then r := { r with baseType := 0 }', '      pure ()'),
 'tile-cobweb-parity-flipped': ('    else if type == 51 then\n      if (x + y) % 2 == 0 then', '    else if type == 51 then\n      if (x + y) % 2 == 1 then'),
 'tile-184-no-627': ('      if tile.frameX.toInt32 / 22 == 10 then', '      if false then'),
 'tile-160-color-kept': ('  if type == 160 then return { r with color := 0 }\n', ''),
 'tile-torch-default-option': ('#[4, 15, 19,', '#[15, 19,'),
 'tile-unbreakable-debug-ignored': ('  if env.showUnbreakableWall && tile.wall == 350 then return r\n', ''),
 'wall-liquid-threshold-ge': ('  if tile.liquid > 32 then', '  if tile.liquid ≥ 32 then'),
 'wall-fullbright-ignored': ('  if tile.wall > 0 && tile.fullbrightWall && !invisible then r := { r with newLight := 255 }\n', ''),
 'wall-count-unchecked': ('  if invisible || !(tile.wall > 0) || !(tile.wall < lk.wallCount) then return r', '  if invisible || !(tile.wall > 0) then return r'),
 'wall-21-color-kept': ('  if wall == 21 || (wall ≥ 88', '  if (wall ≥ 88'),
 'wall-27-option-0': ('  if wall == 27 then return { r with baseOption := x % 2 }', '  if wall == 27 then return { r with baseOption := 0 }'),
 'bg-sky-count-255': ('return (← calcSkyGradient env lk.skyPosition 256 y, 255)', 'return (← calcSkyGradient env lk.skyPosition 255 y, 255)'),
 'bg-remix-ignored': ('    if env.remixWorld then return (100, 5)\n', ''),
 'bg-underworld-199': ('  if !(y < env.maxTilesY - 200) then', '  if !(y < env.maxTilesY - 199) then'),
 'bg-rock-le': ('  if Float.ofInt y.toInt < env.rockLayer then return', '  if Float.ofInt y.toInt ≤ env.rockLayer then return'),
 'bg-snow-scan-inverted': ('    if !env.sceneArea.contains x y then', '    if env.sceneArea.contains x y then'),
 'bg-snow-step-9': ('          j := j + 10', '          j := j + 9'),
 'bg-snowiness-unclamped': ('(clampSingle env.sceneSnowiness 0 1 * 255)', '(env.sceneSnowiness * 255)'),
 'bg-generating-ignored': ('  if !env.generatingWorld then', '  if true then'),
 'create-bg-light-not-reset': ('    r := { r with color := 0, newLight := light.toNat.toInt32 }', '    r := { r with color := 0 }'),
 'color-light-255-shortcut-removed': ('  if t.light == 255 then return c\n', ''),
 'color-light-over-256': ('  let l : Float32 := t.light.toNat.toFloat32 / 255', '  let l : Float32 := t.light.toNat.toFloat32 / 256'),
 'paint-no-max-swap': ('  if g > r then\n    let t := r\n    r := g\n    g := t\n', ''),
 'paint-29-factor': ('    let k := b * 0.3', '    let k := b * 0.25'),
 'paint-30-wall-range-ignored': ('    if !(type < lk.wallRangeStart) && !(type > lk.wallRangeEnd) then', '    if false then'),
 'paintcolor-13-unmapped': ('  if c == 1 || c == 13 then', '  if c == 1 then'),
}

run = Path(sys.argv[1]).resolve(); corpus = Path(sys.argv[2]).resolve()
run.mkdir(exist_ok=False)
results = []
for name, (old, new) in M.items():
    n = SRC.count(old)
    if n != 1:
        results.append({'name': name, 'status': 'invalid-mutation', 'occurrences': n}); print(name, 'invalid', n, flush=True); continue
    src = run / f'{name}.lean'
    src.write_text(SRC.replace(old, new))
    t = time.time()
    b = subprocess.run([sys.executable, '-I', str(HERE / 'build.py'), str(run / name), str(HERE / 'ReplayMap.lean'), '--engine', str(src)], capture_output=True, text=True)
    exe = run / name / 'replay'
    if b.returncode or not exe.exists():
        status, tail = 'buildfailure', (b.stdout + b.stderr)[-400:]
    else:
        r = subprocess.run([str(exe), str(corpus)], capture_output=True, text=True)
        (run / f'{name}.replay.log').write_text(r.stdout + r.stderr)
        status = {0: 'SURVIVED', 1: 'detected'}.get(r.returncode, f'exit{r.returncode}')
        tail = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''
    rec = {'name': name, 'status': status, 'mutantSourceSha256': __import__('hashlib').sha256(src.read_bytes()).hexdigest(), 'seconds': round(time.time() - t, 1), 'summary': tail}
    results.append(rec); print(json.dumps(rec), flush=True)
(run / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
print('detected', sum(r['status'] == 'detected' for r in results), 'of', len(results))
