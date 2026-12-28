"""Compile private production mutants, then require native-record runtime mismatches."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess
root=Path(__file__).resolve().parent
repo=root.parent.parent
base=root/'lean-build'
exe=shutil.which('lean')
interaction='OriginalCandleInteraction'
cursor='OriginalCursorItemIcon'
changes=[
 (interaction,'omit-workbench-hover',[('if tile.type == 18 &&','if false &&')]),
 (interaction,'omit-left-cell',[('(tile.frameX == 0 || tile.frameX == 18)','(tile.frameX == 18)')]),
 (interaction,'omit-right-cell',[('(tile.frameX == 0 || tile.frameX == 18)','(tile.frameX == 0)')]),
 (interaction,'wrong-workbench-item',[('then some 36','then some 37')]),
 (interaction,'workbench-toggles-like-candle',[('  | 49 => some 148','  | 18 => some 36\n  | 49 => some 148')]),
 (interaction,'hover-requires-click',[('  state := hover state tile (point == input.tileTarget)','  if input.controlUseTile then state := hover state tile (point == input.tileTarget)')]),
 (interaction,'smart-target-always-hovers',[('hover state tile (point == input.tileTarget)','hover state tile true')]),
 (interaction,'noThrow-one',[('state with noThrow := 2','state with noThrow := 1')]),
 (interaction,'hover-clears-text',[('cursorItemIconID := item }','cursorItemIconID := item, cursorItemIconText := "" }')]),
 (interaction,'hover-clears-push',[('cursorItemIconID := item }','cursorItemIconID := item, cursorItemIconPush := 0 }')]),
 (interaction,'wires-block-hover',[('  let point := if input.smartInteractShowingGenuine','  if input.wiresUIOpen then return { state }\n  let point := if input.smartInteractShowingGenuine')]),
 (interaction,'gamepad-keeps-empty-icon',[('if point == input.tileTarget && input.usingGamepad && state.cursorItemIconText.isEmpty then','if false then')]),
 (cursor,'reject-workbench-icon',[(' || id == 36','')]),
 (cursor,'workbench-fitted-to-sixteen',[('21 x y input.cursorScale color','21 x y (if type == 36 then input.cursorScale * 0.5 else input.cursorScale) color')]),
 (cursor,'workbench-width-twenty',[('single visual.texW * input.cursorScale * 0.5','single (if type == 36 then 20 else visual.texW) * input.cursorScale * 0.5')]),
 (cursor,'workbench-height-twenty',[('single visual.texH * input.cursorScale * 0.5','single (if type == 36 then 20 else visual.texH) * input.cursorScale * 0.5')]),
 (cursor,'workbench-offset-sixteen',[('let offset := 10 + input.iconPush','let offset := (if type == 36 then 16 else 10) + input.iconPush')]),
 (cursor,'workbench-fixed-scale',[('21 x y input.cursorScale color','21 x y (if type == 36 then 1 else input.cursorScale) color')]),
]
results=[]
for stem,name,edits in changes:
 source=repo/'Lean4Terria'/(stem+'.lean')
 original=source.read_text();changed=original
 for old,new in edits:
  assert changed.count(old)==1,(name,old,changed.count(old))
  changed=changed.replace(old,new)
 d=root/'mutations'/name
 lib=d/'lib'/'Lean4Terria'
 lib.mkdir(parents=True,exist_ok=False)
 for dep in (base/'Lean4Terria').iterdir():
  if dep.name!=stem+'.olean': (lib/dep.name).symlink_to(dep.absolute())
 mutation=d/(stem+'.lean');mutation.write_text(changed)
 env=dict(os.environ,LEAN_PATH=str(d/'lib')+':'+str(base))
 p=subprocess.run([exe,'-o',str(lib/(stem+'.olean')),str(mutation)],cwd=repo,env=env,capture_output=True,text=True,timeout=60)
 (d/'compile.log').write_text(p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+' failed compilation: '+p.stdout+p.stderr)
 driver=root/('InteractionReplay.lean' if stem==interaction else 'CursorReplay.lean')
 native=root/('meta-cgtotpw2/native.json' if stem==interaction else 'cursor-ihqj5xf1/native.json')
 p=subprocess.run([exe,'--run',str(driver),str(native)],cwd=repo,env=env,capture_output=True,text=True,timeout=60)
 out=p.stdout+p.stderr
 (d/'replay.log').write_text(out)
 if p.returncode==0 or 'uncaught exception:' not in out or ': error:' in out:
  raise RuntimeError(name+' failed to reach runtime mismatch: '+out)
 fail=next(x for x in out.splitlines() if 'uncaught exception:' in x)
 results.append(dict(name=name,module=stem,compiled=True,detected=True,firstFailure=fail,productionSHA256=hashlib.sha256(source.read_bytes()).hexdigest(),mutantSHA256=hashlib.sha256(mutation.read_bytes()).hexdigest()))
 print(name,'COMPILED / DETECTED',flush=True)
(root/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
