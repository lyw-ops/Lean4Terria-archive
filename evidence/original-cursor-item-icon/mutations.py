"""Compile each isolated renderer/cache/clock mutant and require a runtime native-record mismatch."""
from pathlib import Path
import json,os,shutil,subprocess,sys
root=Path(__file__).resolve().parent;repo=root.parent.parent;source=repo/'Lean4Terria/OriginalCursorItemIcon.lean';text=source.read_text();native=Path(sys.argv[1]).resolve(strict=True)
mutants=[
 ('mouse-plus-sixteen',[('let offset := 10 + input.iconPush','let offset := 16 + input.iconPush')]),
 ('ignore-icon-push',[('let offset := 10 + input.iconPush','let offset := 10')]),
 ('omit-hitbox-center',[(' + single visual.texW * input.cursorScale * 0.5',''),(' + single visual.texH * input.cursorScale * 0.5','')]),
 ('fixed-one-scale',[('21 x y input.cursorScale color','21 x y 1 color')]),
 ('wrong-sixteen-fit',[('21 x y input.cursorScale color','21 x y (input.cursorScale * 0.8) color')]),
 ('ignore-npc-guard',[('input.hoveringOverNPC || input.mouseInterface','input.mouseInterface')]),
 ('ignore-mouse-interface',[('input.hoveringOverNPC || input.mouseInterface','input.hoveringOverNPC')]),
 ('raw-type-instead-of-display-air',[('input.iconEnabled && type != 0 && input.mouseDisplayItemIsAir','input.iconEnabled && type != 0 && input.mouseItemType == 0')]),
 ('mirror-base-candle',[('  return { cache, sprites }','  return { cache, sprites := sprites.map fun s => if input.iconReversed then { s with effects := 1 } else s }')]),
 ('selected-alpha-overrides-explicit-icon',[('let color := if effectiveIconID != 0 then white else','let color := if false then white else')]),
 ('verify-before-entry-guards',[('  if input.hoveringOverNPC || input.mouseInterface then return { cache }\n',''),('  let cache := cache.verify input.mouseX input.mouseY input.selectedItemType','  let cache := cache.verify input.mouseX input.mouseY input.selectedItemType\n  if input.hoveringOverNPC || input.mouseInterface then return { cache }')]),
 ('stationary-cache-counts-down',[('if distance != 0 then cache.time - 1 else cache.time','cache.time - 1')]),
 ('cache-anchor-follows-mouse',[('return { cache with time }','return { cache with time, screenPosition := (single mouseX,single mouseY) }')]),
 ('four-pixels-clears-cache',[('if distance > 4 then','if distance ≥ 4 then')]),
 ('manhattan-cache-distance',[('((dx * dx + dy * dy).toFloat.sqrt).toFloat32','dx.abs + dy.abs')]),
 ('cache-ignores-selection',[('  if cache.selectedItemID != selectedItemID then time := 0','')]),
 ('cached-path-uses-display-air',[('cache.time > 0 && input.mouseItemType < 1','cache.time > 0 && input.mouseDisplayItemIsAir')]),
 ('skip-draw-verification',[('let cache := cache.verify input.mouseX input.mouseY input.selectedItemType','let cache := cache')]),
 ('clock-speed-sixteen',[('single clock.direction * 0.015','single clock.direction * 0.016')]),
 ('single-lower-clamp',[('if alpha.toFloat ≤ 0.6 then','if alpha ≤ 0.6 then')]),
 ('strict-upper-clamp',[('if alpha ≥ 1 then','if alpha > 1 then')]),
 ('missing-final-scale-offset',[('scale := (alpha * 0.3 + 0.7) + 0.1','scale := alpha * 0.3 + 0.7')]),
]
results=[]
for name,edits in mutants:
 changed=text
 for old,new in edits:
  assert changed.count(old)==1,(name,old,changed.count(old));changed=changed.replace(old,new)
 d=root/'mutations'/name;lib=d/'lib/Lean4Terria';lib.mkdir(parents=True,exist_ok=True)
 (d/source.name).write_text(changed)
 for dep in (repo/'.lake/build/lib/lean/Lean4Terria').iterdir():
  if dep.name.startswith(source.stem+'.'):continue
  dst=lib/dep.name
  if not dst.exists():dst.symlink_to(dep)
 env=dict(os.environ,LEAN_PATH=str(d/'lib')+':'+str(repo/'.lake/build/lib/lean'));exe=shutil.which('lean')
 p=subprocess.run([exe,'-o',str(lib/(source.stem+'.olean')),str(d/source.name)],cwd=repo,env=env,text=True,capture_output=True,timeout=90)
 (d/'compile.log').write_text(p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+' compile failed: '+p.stdout+p.stderr)
 p=subprocess.run([exe,'--run',str(root/'Replay.lean'),str(native)],cwd=repo,env=env,text=True,capture_output=True,timeout=90)
 out=p.stdout+p.stderr;(d/'replay.log').write_text(out)
 if p.returncode==0 or 'uncaught exception:'not in out or ': error:'in out:raise RuntimeError(name+' did not reach runtime mismatch: '+out)
 results.append(dict(name=name,compiled=True,detected=True,firstFailure=next(line for line in out.splitlines()if'uncaught exception:'in line)))
 print(name,'COMPILED / DETECTED',flush=True)
(root/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
