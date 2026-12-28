from pathlib import Path
import os,subprocess,json
root=Path(__file__).resolve().parent;repo=root.parents[1]
source=(repo/'Lean4Terria/OriginalManaHeat.lean').read_text()
mutants={
 'constant-heat-bonus':('state.latestBonus * (remaining / duration)','state.latestBonus'),
 'skip-only-initial-heat':('if state.heat == 1 then return rng','if state.heat != 0 then return rng'),
 'omit-success-scales':('let (_, next) := rng.next 10 26\n      let (_, next) := next.sample\n      let (_, next) := next.sample','let next := rng'),
 'old-timer-fraction':('Float32.ofInt (buffTimeBefore - 1)','Float32.ofInt buffTimeBefore'),
 'omit-clone-draws':('let (pool,clone,rng) := result.pool.create request result.random','let (pool,clone,rng) := (result.pool,(none : Option DustParticle),result.random)'),
 'clone-does-not-copy-frame':('slot := clone.slot,scale := particle.scale*0.4','slot := clone.slot,frame := clone.frame,scale := particle.scale*0.4'),
 'omit-player-displacement':('if p.customPlayer then p := {p with position := p.position+playerDelta}','if false then p := {p with position := p.position+playerDelta}'),
 'omit-dust-damping':('p.velocity.y*0.98','p.velocity.y*1'),
 'reset-fade-too-early':('if p.scale > p.fadeIn then p := {p with fadeIn := 0}','if true then p := {p with fadeIn := 0}'),
 'opaque-heat-dust':('def Particle.getAlpha (p : Particle) : Color := {p.color with a := 0}','def Particle.getAlpha (p : Particle) : Color := {p.color with a := 255}'),
 'add-four-pixel-offset':('(p.position.x-view.position.x) (p.position.y-view.position.y)','(p.position.x-view.position.x+4) (p.position.y-view.position.y+4)'),
 'omit-overlay-pass':('if p.color.packed != 0 && overlay.packed != 0 then','if false then'),
 'omit-draw-culling':('if x+4 ≤ left || x ≥ left+(view.width:Int)+2000 || y+4 ≤ top || y ≥ top+(view.height:Int)+2100 then','if false then'),
}
results=[]
for name,(old,new) in mutants.items():
 assert source.count(old)==1,(name,source.count(old))
 home=root/'mutants'/name;target=home/'Lean4Terria';target.mkdir(parents=True,exist_ok=True)
 for sourceOlean in (repo/'.lake/build/lib/lean/Lean4Terria').rglob('*.olean'):
  if sourceOlean.name=='OriginalManaHeat.olean':continue
  q=target/sourceOlean.relative_to(repo/'.lake/build/lib/lean/Lean4Terria');q.parent.mkdir(parents=True,exist_ok=True)
  if not q.exists():q.symlink_to(sourceOlean)
 path=target/'OriginalManaHeat.lean';path.write_text(source.replace(old,new));env=dict(os.environ,LEAN_PATH=str(home))
 p=subprocess.run(['lean','-o',str(target/'OriginalManaHeat.olean'),str(path)],cwd=repo,env=env,capture_output=True,text=True,timeout=120)
 (home/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stdout,p.stderr)
 replay='Replay.lean' if name in ['constant-heat-bonus','skip-only-initial-heat','omit-success-scales','old-timer-fraction'] else 'DrawReplay.lean' if name in ['opaque-heat-dust','add-four-pixel-offset','omit-overlay-pass','omit-draw-culling'] else 'ClientReplay.lean'
 p=subprocess.run(['lean','--run',str(root/replay),str(root/'heat-a4guwv6f/native.json')],cwd=repo,env=env,capture_output=True,text=True,timeout=120)
 log=p.stdout+p.stderr;(home/'replay.log').write_text(log)
 failure=next((s for s in log.splitlines()if s.startswith('uncaught exception:')),None)
 assert p.returncode and failure,(name,p.returncode,log)
 results.append(dict(name=name,compiled=True,detected=True,firstDifference=failure));print(name,failure[:180],flush=True)
 (root/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
print('PASS',len(results),'compiled native negative controls')
