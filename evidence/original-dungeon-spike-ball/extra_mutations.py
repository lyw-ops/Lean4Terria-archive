"""Compile incorrect NPC70 drawing/cache rules, then require native field mismatches."""
from pathlib import Path
import json
import os
import subprocess
import sys
root=Path(__file__).resolve().parent
repo=root.parents[1]
source=(repo/'Lean4Terria/OriginalDungeonSpikeBall.lean').read_text()
near=Path(sys.argv[1]).resolve()
drawing=Path(sys.argv[2]).resolve()
mutants={
 'near-moving-position':('let ax := e.body.ai1.toInt32.toInt','let ax := e.body.position.x.toInt32.toInt','near'),
 'near-includes-inactive':('e.body.active && x < ax + 20','x < ax + 20','near'),
 'near-inclusive-edge':('x < ax + 20 && ax < x + 600','x ≤ ax + 20 && ax ≤ x + 600','near'),
 'near-floor-anchor':('e.body.ai1.toInt32.toInt','e.body.ai1.floor.toInt32.toInt','near'),
 'draw-chain-step':('let fraction : Float32 := 12 / distance','let fraction : Float32 := 10 / distance','draw'),
 'draw-final-chain-height':('sourceHeight := distance.toInt32.toInt - 20 + 12','sourceHeight := 12','draw'),
 'draw-base-texture':('"Images/Spike_Base"','"Images/Chain"','draw'),
 'draw-no-rotation-writeback':('rotation := angle','rotation := n.rotation','draw'),
 'draw-omit-height-offset':(' + 4 + (-4 * n.scale) + n.gfxOffY',' + 4 + n.gfxOffY','draw'),
 'draw-alpha-on-chain':('(layoutColor light) angle 6 6 1 1','(litColor n light) angle 6 6 1 1','draw'),
 'draw-omit-flip':('(if n.spriteDirection == 1 then 1 else 0)','0','draw'),
 'draw-ignore-body-light-position':('let light := lighting tx ty','let light := lighting 0 0','draw'),
}
results=[]
for name,(old,new,kind) in mutants.items():
 assert source.count(old)==1,(name,source.count(old))
 home=root/'extra-mutants'/name;target=home/'Lean4Terria';target.mkdir(parents=True,exist_ok=True)
 deps=repo/'.lake/build/lib/lean/Lean4Terria'
 for artifact in deps.rglob('*.olean'):
  rel=artifact.relative_to(deps)
  if rel==Path('OriginalDungeonSpikeBall.olean'):continue
  dest=target/rel;dest.parent.mkdir(parents=True,exist_ok=True)
  if not dest.exists():dest.symlink_to(artifact)
 path=target/'OriginalDungeonSpikeBall.lean';path.write_text(source.replace(old,new))
 env=dict(os.environ,LEAN_PATH=str(home))
 build=subprocess.run(['lean','-o',str(target/'OriginalDungeonSpikeBall.olean'),str(path)],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
 (home/'compile.log').write_text(build.stdout+build.stderr)
 assert build.returncode==0,(name,build.stdout,build.stderr)
 run=subprocess.run(['lean','--run',str(root/('NearReplay.lean' if kind=='near' else 'DrawReplay.lean')),str(near if kind=='near' else drawing)],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
 (home/'replay.log').write_text(run.stdout+run.stderr)
 failure=next((s for s in (run.stdout+run.stderr).splitlines() if s.startswith('uncaught exception:')),None)
 assert run.returncode!=0 and failure,(name,run.returncode,run.stdout[-1000:],run.stderr[-1000:])
 results.append(dict(name=name,kind=kind,compiled=True,detected=True,firstDifference=failure))
 (root/'extra-mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
 print('DETECTED',name,failure[:220],flush=True)
print('PASS all',len(results),'compiled NPC70 NearSpikeBall/drawing negative controls',flush=True)
