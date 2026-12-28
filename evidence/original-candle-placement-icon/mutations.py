"""Successfully compile isolated source mutants, then require native-record runtime detection."""
from pathlib import Path
import json,os,shutil,subprocess,sys
root=Path(__file__).resolve().parent;repo=root.parent.parent
source=repo/'Lean4Terria/OriginalCandlePlacement.lean';text=source.read_text();native=Path(sys.argv[1]).resolve(strict=True)
mutants=[
 ('skip-owner-caller-gate','input.ownerCodeReached && !input.noBuilding','!input.noBuilding'),
 ('skip-no-building','input.ownerCodeReached && !input.noBuilding','input.ownerCodeReached'),
 ('enable-all-selected-types','&& isCandleItem input.item &&','&& true &&'),
 ('water-only','&& isCandleItem input.item &&','&& input.item == 148 &&'),
 ('omit-reach','input.target.any (inReach input.body)','input.target.isSome'),
 ('omit-tile-target-desired','&& input.tileTargetDesired','&& true'),
 ('use-never-enables','input.ownerCodeReached && !input.noBuilding','false && input.ownerCodeReached && !input.noBuilding'),
 ('out-of-reach-only','input.target.any (inReach input.body)','!(input.target.any (inReach input.body))'),
]
results=[]
for name,old,new in mutants:
 assert text.count(old)==1,(name,old,text.count(old))
 d=root/'mutations'/name;lib=d/'lib/Lean4Terria';lib.mkdir(parents=True,exist_ok=False)
 (d/source.name).write_text(text.replace(old,new))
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
