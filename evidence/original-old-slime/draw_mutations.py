"""Compile incorrect NPC685 drawing/cache rules, then require native field mismatches."""
from pathlib import Path
import json
import os
import subprocess
import sys
root=Path(__file__).resolve().parent
repo=root.parents[1]
source=(repo/'Lean4Terria/OriginalOldSlime.lean').read_text()
trace=Path(sys.argv[1]).resolve()
mutants={
 'omit-trail-cache-update':('let oldPos := #[n.position] ++ enemy.oldPos.extract 0 9','let oldPos := enemy.oldPos'),
 'use-old-position-zero':('let old := enemy.oldPos[9]?.getD','let old := enemy.oldPos[0]?.getD'),
 'uniform-draw-scale':('color := litColor n light, rotation, scale, flip','color := litColor n light, rotation, scale := ⟨n.scale, n.scale⟩, flip'),
 'wobble-while-airborne':('if (old.x != 0 || old.y != 0) && n.velocity.y == 0 then','if (old.x != 0 || old.y != 0) then'),
 'mathematical-floor':('x := single x.toInt32.toInt','x := x.floor'),
 'omit-left-snap':('if remainder < 2 then x := x - remainder','if false then x := x - remainder'),
 'flip-with-movement-direction':('flip := n.spriteDirection == 1','flip := n.direction == 1'),
 'ignore-alpha':('color := litColor n light','color := light'),
 'ignore-gfx-offset':(' + n.gfxOffY',' + 0'),
 'omit-wobble-rotation':('rotation := rotation + wave * 0.7853981852531433 * 0.1 * single n.spriteDirection','rotation := n.rotation'),
}
results=[]
for name,(old,new) in mutants.items():
 assert source.count(old)==1,(name,source.count(old))
 home=root/'draw-mutants'/name;target=home/'Lean4Terria';target.mkdir(parents=True,exist_ok=True)
 deps=repo/'.lake/build/lib/lean/Lean4Terria'
 for artifact in deps.rglob('*.olean'):
  rel=artifact.relative_to(deps)
  if rel==Path('OriginalOldSlime.olean'):continue
  dest=target/rel;dest.parent.mkdir(parents=True,exist_ok=True)
  if not dest.exists():dest.symlink_to(artifact)
 path=target/'OriginalOldSlime.lean';path.write_text(source.replace(old,new))
 env=dict(os.environ,LEAN_PATH=str(home))
 build=subprocess.run(['lean','-o',str(target/'OriginalOldSlime.olean'),str(path)],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
 (home/'compile.log').write_text(build.stdout+build.stderr)
 assert build.returncode==0,(name,build.stdout,build.stderr)
 run=subprocess.run(['lean','--run',str(root/'DrawReplay.lean'),str(trace)],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
 (home/'replay.log').write_text(run.stdout+run.stderr)
 failure=next((s for s in (run.stdout+run.stderr).splitlines() if s.startswith('uncaught exception:')),None)
 assert run.returncode!=0 and failure,(name,run.returncode,run.stdout[-1000:],run.stderr[-1000:])
 results.append(dict(name=name,compiled=True,detected=True,firstDifference=failure))
 (root/'draw-mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
 print('DETECTED',name,failure[:220],flush=True)
print('PASS all',len(results),'compiled NPC685 drawing negative controls',flush=True)
