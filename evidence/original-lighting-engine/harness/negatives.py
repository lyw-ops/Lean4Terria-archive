"""Compiled negative controls: each mutant is a textual edit of the formal engine source, built with
build.py (--engine) into its own directory and replayed on the shipped-Mono arm64 corpus.
detected = replay exit 1; survived = exit 0; buildfailure = no executable. Every result (and log) kept.

    python3 -I negatives.py RUN_DIR CORPUS
"""
import json, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = Path('~/Documents/ChatGPT/Lean4Terria')
SRC = (REPO / 'Lean4Terria/OriginalLightingEngine.lean').read_text()

M = {
 # ---- ProcessArea / phase 0 ----
 'mapdelay-decremented-gates-export': ('      if main.mapDelay > 0 then\n        pure (s, { main with mapDelay := main.mapDelay - 1, renderCount := 3 })\n      else\n',
   '      if main.mapDelay - 1 > 0 then\n        pure (s, { main with mapDelay := main.mapDelay - 1, renderCount := 3 })\n      else if main.mapDelay > 0 then do\n        let main ← exportToMiniMap c s.engine { main with mapDelay := main.mapDelay - 1 }\n        pure (s, { main with renderCount := 3 })\n      else\n'),
 'mapdelay-zero-also-delays': ('      if main.mapDelay > 0 then\n', '      if main.mapDelay ≥ 0 then\n'),
 'phase0-rendercount-0': ('pure (s, { main with renderCount := 3 })', 'pure (s, { main with renderCount := 0 })'),
 'phase1-skips-scene-metrics': ('      c.updateSceneMetrics\n', ''),
 'phase2-rendercount-2': ('pure (s, { main with renderCount := 1 })', 'pure (s, { main with renderCount := 2 })'),
 'invalid-state-runs-blur-then-faults': ('    | _ => pure (s, main)\n', '    | _ => do\n      let s ← processBlurPresent c s\n      pure (s, { main with renderCount := 2 })\n'),
 'invalid-state-runs-blur-no-fault': ('    | _ => pure (s, main)\n  -- `TimeLogger.LightingByPass[_state].AddTime(start)`: `TimeLogData[4]`\n  let st := s.engine.state\n  if st < 0 || st ≥ 4 then throw (Fault.lightingPassIndex st)\n',
   '    | _ => do\n      let s ← processBlurPresent c s\n      pure (s, { main with renderCount := 2 })\n'),
 'invalid-state-increments-no-fault': ('  if st < 0 || st ≥ 4 then throw (Fault.lightingPassIndex st)\n', ''),
 # ---- ExportToMiniMap ----
 'minimap-no-border-offset': ('let area : Rectangle := ⟨a.x + 28, a.y + 28, a.width - 56, a.height - 56⟩', 'let area : Rectangle := ⟨a.x, a.y, a.width, a.height⟩'),
 'minimap-reads-working-map': ('let v ← liftMap (e.activeLightMap.get (x - a.x) (y - a.y))', 'let v ← liftMap (e.workingLightMap.get (x - a.x) (y - a.y))'),
 'minimap-no-min-255': ("  let i := if (255 : Int32) > i then i else 255\n", ''),
 'minimap-mathhelper-max': ('  if a > b then a else if a.isNaN then a else b', '  if a > b then a else b'),
 'minimap-sum-not-max': ('  let l := mathMaxSingle (mathMaxSingle v.x v.y) v.z', '  let l := (v.x + v.y + v.z) / 3'),
 'minimap-no-scene-clip': ('  let area := Rect.intersect area (← c.sceneArea)\n', ''),
 'minimap-world-not-inflated': ('(Rectangle.mk 0 0 maxX maxY).inflate (-40) (-40)', '(Rectangle.mk 0 0 maxX maxY)'),
 'minimap-no-updatemap': ('  return { main with updateMap := some area }', '  return main'),
 'minimap-ignores-mapenabled': ('  unless (← c.mapEnabled) do return main\n', ''),
 'parallel-negative-is-empty': ('  if count < 0 then throw (Fault.map (.negativeParallelRange count))\n  if fromInclusive', '  if count < 0 then return\n  if fromInclusive'),
 # ---- ProcessScan / ExportTo ----
 'scan-no-scanner-update': ('  let scanner := s.scanner.update\n', '  let scanner := s.scanner\n'),
 'scan-update-twice': ('  let scanner := s.scanner.update\n', '  let scanner := s.scanner.update.update\n'),
 'scan-drawinvisible-not-stored': ('  let scanner := { s.scanner with drawInvisibleWalls }\n', '  let scanner := s.scanner\n'),
 'scan-ignores-echo': ('  if ← c.echoMonolith then return true\n', ''),
 'scan-null-check-center-only': ('  if ← c.tileIsNull (x + 1) y then return true\n  if ← c.tileIsNull (x - 1) y then return true\n  if ← c.tileIsNull x (y - 1) then return true\n  c.tileIsNull x (y + 1)',
   '  return false'),
 'scan-inworld-fluff-0': ('  if !inWorld maxX maxY x y 1 then return true', '  if !inWorld maxX maxY x y 0 then return true'),
 'scan-negative-width-empty': ('  if count < 0 then throw (Fault.map (.negativeParallelRange count))\n  if Rect.left area', '  if count < 0 then return { s with scanner }\n  if Rect.left area'),
 # ---- ProcessBlur / Present ----
 'blur-without-present': ('  return { s with engine := e.present }', '  return { s with engine := e }'),
 'blur-capturing-ignored': ('  let e ← liftMap (s.engine.processBlur decay count capturing)', '  let e ← liftMap (s.engine.processBlur decay count false)'),
 # ---- lifecycle ----
 'create-scanner-seed-last': ('  let scannerSeed ← nextGuidHash\n  let activeSeed ← nextGuidHash\n  let workingSeed ← nextGuidHash\n',
   '  let activeSeed ← nextGuidHash\n  let workingSeed ← nextGuidHash\n  let scannerSeed ← nextGuidHash\n'),
 'rebuild-swaps-map-seeds': ('  let activeSeed ← nextGuidHash\n  let workingSeed ← nextGuidHash\n  return { s with engine',
   '  let workingSeed ← nextGuidHash\n  let activeSeed ← nextGuidHash\n  return { s with engine'),
 'clear-resets-state': ('def clear (s : State) : State := { s with engine := s.engine.clear }', 'def clear (s : State) : State := { s with engine := { s.engine.clear with state := 0 } }'),
 'addlight-gate-ignores-netmode': ('if gamePaused then s else if netMode == 2 then s else', 'if gamePaused then s else'),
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
    b = subprocess.run([sys.executable, '-I', str(HERE / 'build.py'), str(run / name), str(HERE / 'ReplayEngine.lean'), '--engine', str(src)], capture_output=True, text=True)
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
