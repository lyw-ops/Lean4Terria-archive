"""Require successfully compiled mana-refill mutations to fail native comparisons."""
from pathlib import Path
import json
import os
import subprocess
import sys
root=Path(__file__).resolve().parent
repo=root.parents[1]
source=(repo/'Lean4Terria/OriginalManaRefillEffects.lean').read_text()
data=Path(sys.argv[1]).resolve()
mutants={
 'ignore-restored-gate':('input.localPlayer && input.restored &&','input.localPlayer &&','replay'),
 'ignore-maximum-gate':('input.mana >= input.maximum','true','replay'),
 'ignore-local-player':('input.localPlayer && input.restored','input.restored','replay'),
 'ignore-animation-gate':('input.itemAnimation > 0 || input.reuseDelay > 0','input.reuseDelay > 0','replay'),
 'ignore-reuse-gate':('input.itemAnimation > 0 || input.reuseDelay > 0','input.itemAnimation > 0','replay'),
 'ignore-mana-v2-switch':('input.manaV2 && (','true && (','replay'),
 'only-four-attempts':('for _ in [:5] do','for _ in [:4] do','replay'),
 'wrong-scale-range':('random.next 20 26','random.next 0 6','replay'),
 'client-no-allocation':('pool.create request next','({ pool with enabled := false }).create request next','replay'),
 'ignore-pool-occupancy':('pool := nextPool','pool := pool','replay'),
 'wrong-dust-type':('typeId := 45, alpha := 255','typeId := 44, alpha := 255','replay'),
 'wrong-alpha':('typeId := 45, alpha := 255','typeId := 45, alpha := 0','replay'),
 'no-gravity-flag-omitted':('noGravity := true','noGravity := false','replay'),
 'omit-creation-half-speed':('velocity := ⟨dust.velocity.x * 0.5, dust.velocity.y * 0.5⟩','velocity := dust.velocity','replay'),
 'wrong-update-damping':('dust.velocity.x * 0.94, dust.velocity.y * 0.94','dust.velocity.x, dust.velocity.y','replay'),
 'omit-wet-half-movement':('if wet then 0.5 else 1','if wet then 1 else 1','replay'),
 'omit-small-scale-decay':('if scale < 1 then scale - 0.06 else scale','scale','replay'),
 'wrong-light-strength':('r := amount * 0.6','r := amount * 0.5','replay'),
 'ordinary-alpha-formula':('((single (255 - alpha) / 255) + 3) / 4','single (255 - alpha) / 255','replay'),
 'wrong-draw-origin':('rgba dust.rotation 4 4 dust.scale dust.scale','rgba dust.rotation 0 0 dust.scale dust.scale','draw'),
 'wrong-camera-truncation':('view.position.x.toInt32.toInt - 1000','(view.position.x - 1000).toInt32.toInt','draw'),
 'omit-draw-active-writeback':('particle with active := false','particle with active := true','draw'),
}
results=[]
for name,(old,new,kind) in mutants.items():
 assert source.count(old)==1,(name,source.count(old))
 home=root/'mutants'/name;target=home/'Lean4Terria';target.mkdir(parents=True,exist_ok=True)
 deps=repo/'.lake/build/lib/lean/Lean4Terria'
 for artifact in deps.rglob('*.olean'):
  rel=artifact.relative_to(deps)
  if rel==Path('OriginalManaRefillEffects.olean'):continue
  dest=target/rel;dest.parent.mkdir(parents=True,exist_ok=True)
  if not dest.exists():dest.symlink_to(artifact)
 path=target/'OriginalManaRefillEffects.lean';path.write_text(source.replace(old,new))
 env=dict(os.environ,LEAN_PATH=str(home))
 build=subprocess.run(['lean','-o',str(target/'OriginalManaRefillEffects.olean'),str(path)],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
 (home/'compile.log').write_text(build.stdout+build.stderr)
 assert build.returncode==0,(name,build.stdout,build.stderr)
 run=subprocess.run(['lean','--run',str(root/('Replay.lean' if kind=='replay' else 'DrawReplay.lean')),str(data)],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
 (home/'replay.log').write_text(run.stdout+run.stderr)
 failure=next((s for s in (run.stdout+run.stderr).splitlines() if s.startswith('uncaught exception:')),None)
 assert run.returncode!=0 and failure,(name,run.returncode,run.stdout[-1000:],run.stderr[-1000:])
 results.append(dict(name=name,kind=kind,compiled=True,detected=True,firstDifference=failure))
 (root/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
 print('DETECTED',name,failure[:220],flush=True)
print('PASS all',len(results),'compiled mana-refill effects negative controls',flush=True)
