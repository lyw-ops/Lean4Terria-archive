"""Compile one deliberately wrong implementation at a time and require semantic replay failure."""
from pathlib import Path
import os,subprocess,sys,json
root=Path(__file__).resolve().parent
repo=root.parent.parent
source=(repo/'Lean4Terria/OriginalPlayerBuffBar.lean').read_text()
trace=Path(sys.argv[1]).resolve()
mutants={
 'wrong-row-stride':('(ordinal % 11 : Nat) * 38','(ordinal % 11 : Nat) * 40'),
 'draw-with-updated-alpha':('let alpha := output.state.alpha[slot]!','let alpha := min 1 (output.state.alpha[slot]! + 0.1)'),
 'cancel-debuff':(' && !buff.debuff',''),
 'inclusive-hover-border':('input.mouseX > x &&','input.mouseX ≥ x &&'),
 'compact-final-slot':('for index in [:43] do','for index in [:44] do'),
 'wrong-tooltip-margin':('single input.screenWidth-width-24','single input.screenWidth-width-40'),
}
results=[]
for name,(old,new) in mutants.items():
 assert old in source,name
 home=root/'mutants'/name;module=home/'Lean4Terria';module.mkdir(parents=True,exist_ok=True)
 for artifact in (root/'lean-build/Lean4Terria').rglob('*.olean'):
  rel=artifact.relative_to(root/'lean-build/Lean4Terria')
  if rel==Path('OriginalPlayerBuffBar.olean'):continue
  target=module/rel;target.parent.mkdir(parents=True,exist_ok=True)
  if not target.exists():target.symlink_to(artifact.resolve())
 (module/'OriginalPlayerBuffBar.lean').write_text(source.replace(old,new))
 env=dict(os.environ,LEAN_PATH=str(home)+':'+str(repo/'.lake/build/lib/lean'))
 compile=subprocess.run(['lean','-o',str(module/'OriginalPlayerBuffBar.olean'),str(module/'OriginalPlayerBuffBar.lean')],cwd=repo,env=env,capture_output=True,text=True,timeout=120)
 assert compile.returncode==0,(name,compile.stdout,compile.stderr)
 run=subprocess.run(['lean','--run',str(root/'Replay.lean'),str(trace),str(root/'fonts')],cwd=repo,env=env,capture_output=True,text=True,timeout=120)
 (home/'replay.log').write_text(run.stdout+run.stderr)
 assert run.returncode!=0 and 'uncaught exception:' in run.stdout+run.stderr,(name,run.stdout,run.stderr)
 first=(run.stdout+run.stderr).splitlines()[0]
 results.append(dict(name=name,detected=True,firstDifference=first));print('DETECTED',name,first[:160],flush=True)
(root/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
print('PASS all',len(results),'compiled negative controls rejected')
