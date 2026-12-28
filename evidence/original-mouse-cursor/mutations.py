"""Compile isolated pointer/color source mutants before requiring native runtime mismatches."""
from pathlib import Path
import json,os,shutil,subprocess,sys
root=Path(__file__).resolve().parent;repo=root.parent.parent
source=repo/'Lean4Terria/OriginalMouseCursor.lean';text=source.read_text();native=Path(sys.argv[1]).resolve(strict=True)
mutants=[
 ('default-white-mouse',[('def defaultMouseColor : Color := ⟨255, 50, 95, 255⟩','def defaultMouseColor : Color := white')]),
 ('opaque-black-default-border',[('def defaultBorderColor : Color := ⟨64, 64, 64, 64⟩','def defaultBorderColor : Color := ⟨0, 0, 0, 255⟩')]),
 ('initial-color-derived-before-update',[('def initialCursorColor : Color := white','def initialCursorColor : Color := ⟨0, 0, 0, 178⟩')]),
 ('mouse-alpha-controls-cursor-alpha',[('(255 * (clock.alpha * 0.3 + 0.7)).toInt32.toInt','(single mouseColor.a * (clock.alpha * 0.3 + 0.7)).toInt32.toInt')]),
 ('rgb-does-not-pulse',[('(single n * clock.alpha).toInt32.toInt','(single n).toInt32.toInt')]),
 ('alpha-uses-final-scale',[('(255 * (clock.alpha * 0.3 + 0.7)).toInt32.toInt','(255 * clock.scale).toInt32.toInt')]),
 ('rgb-rounds-instead-of-truncates',[('(single n * clock.alpha).toInt32.toInt','(single n * clock.alpha + 0.5).toInt32.toInt')]),
 ('border-alpha-only-gate',[('color.packed != 0','color.a != 0')]),
 ('omit-border',[('if !thickMouse input.borderColor || hidden input then','if true || !thickMouse input.borderColor || hidden input then')]),
 ('border-origin-zero',[('none input.borderColor 0 2 2 scale scale','none input.borderColor 0 0 0 scale scale')]),
 ('border-order-reversed',[('#[(0, 1), (1, 0), (0, -1), (-1, 0)]','#[(-1, 0), (0, -1), (1, 0), (0, 1)]')]),
 ('thick-does-not-offset-foreground',[('return { offset := (2, 2), sprites }','return { offset := (0, 0), sprites }')]),
 ('border-scale-not-inflated',[('let scale := input.cursorScale * 1.1\n  for','let scale := input.cursorScale\n  for')]),
 ('shadow-rgb-quarter',[('single color.r * 0.2','single color.r * 0.25'),('single color.g * 0.2','single color.g * 0.25'),('single color.b * 0.2','single color.b * 0.25')]),
 ('shadow-alpha-not-halved',[('single color.a * 0.5','single color.a')]),
 ('shadow-missing-one-offset',[('(px + 1) (py + 1) none','px py none')]),
 ('foreground-scale-inflated',[('input.cursorScale input.cursorScale\n    return','scale scale\n    return')]),
 ('main-before-shadow',[('return #[shadow, foreground]','return #[foreground, shadow]')]),
 ('wrong-border-texture',[('draw "Images/UI/Cursor_11"','draw "Images/UI/Cursor_0"')]),
 ('sun-grab-hides-world-cursor',[('input.gameMenu && input.alreadyGrabbingSunOrMoon','input.gameMenu || input.alreadyGrabbingSunOrMoon')]),
]
results=[]
for name,edits in mutants:
 changed=text
 for old,new in edits:
  assert changed.count(old)==1,(name,old,changed.count(old));changed=changed.replace(old,new)
 d=root/'mutations'/name;lib=d/'lib/Lean4Terria';lib.mkdir(parents=True,exist_ok=False)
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
 if p.returncode==0 or 'uncaught exception:'not in out or ': error:'in out:raise RuntimeError(name+' no runtime mismatch: '+out)
 results.append(dict(name=name,compiled=True,detected=True,firstFailure=next(line for line in out.splitlines()if'uncaught exception:'in line)))
 print(name,'COMPILED / DETECTED',flush=True)
(root/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
