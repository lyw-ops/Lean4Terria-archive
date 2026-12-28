"""Compile deliberately wrong Gore modules and require real native traces to reject them."""
from pathlib import Path
import json,os,subprocess
root=Path(__file__).resolve().parent;repo=root.parents[1]
source=(repo/'Lean4Terria/OriginalGore.lean').read_text()
mutants={
 'larger-collision-square':('min width height','max width height','Replay.lean','update.json'),
 'omit-ground-friction':('v.x * 0.97','v.x * 1','Replay.lean','update.json'),
 'swap-newgore-roll-order':('let (up, rng) := rng.next 10 31\n  let (side, rng) := rng.next (-20) 21','let (side, rng) := rng.next (-20) 21\n  let (up, rng) := rng.next 10 31','Replay.lean','update.json'),
 'draw-when-pool-full':('if blocked || pool.freeSlots == 0 then','if blocked then','Replay.lean','edges.json'),
 'wrong-nonsticky-fade':('else alpha := alpha + 2','else alpha := alpha + 1','Replay.lean','edges.json'),
 'ignore-unloaded-fallback':('if loaded then min width height else 32','if loaded then min width height else min width height','Replay.lean','edges.json'),
 'subtract-multiframe-offset':('let y := p.position.y - camera.y + single (h / 2)','let y := p.position.y - camera.y + single (h / 2) - 2','DrawReplay.lean','draw.json'),
 'ignore-alpha-rgb':('let factor := single (255 - p.alpha) / 255','let factor : Float32 := 1','DrawReplay.lean','draw.json'),
}
results=[]
for name,(old,new,replay,fixture) in mutants.items():
    assert source.count(old)==1,(name,source.count(old))
    home=root/'mutants'/name;target=home/'Lean4Terria';target.mkdir(parents=True,exist_ok=True)
    for p in (repo/'.lake/build/lib/lean/Lean4Terria').rglob('*.olean'):
        if p.name=='OriginalGore.olean':continue
        q=target/p.relative_to(repo/'.lake/build/lib/lean/Lean4Terria');q.parent.mkdir(parents=True,exist_ok=True)
        if not q.exists():q.symlink_to(p)
    path=target/'OriginalGore.lean';path.write_text(source.replace(old,new))
    env=dict(os.environ,LEAN_PATH=str(home))
    compile=subprocess.run(['lean','-o',str(target/'OriginalGore.olean'),str(path)],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
    (home/'compile.log').write_text(compile.stdout+compile.stderr)
    assert compile.returncode==0,(name,compile.stdout,compile.stderr)
    run=subprocess.run(['lean','--run',str(root/replay),str(root/'work'/fixture)],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
    log=run.stdout+run.stderr;(home/'replay.log').write_text(log)
    failure=next((s for s in log.splitlines() if s.startswith('uncaught exception:')),None)
    assert run.returncode!=0 and failure,(name,run.returncode,log[-2000:])
    results.append(dict(name=name,compiled=True,detected=True,firstDifference=failure))
    (root/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
    print('DETECTED',name,failure[:160],flush=True)
print('PASS',len(results),'compiled native negative controls',flush=True)
