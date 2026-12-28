"""Compile incorrect NPC70 drawing/cache rules, then require native field mismatches."""
from pathlib import Path
import json
import os
import subprocess
import sys
root=Path(__file__).resolve().parent
repo=root.parents[1]
source=(repo/'Lean4Terria/OriginalDungeonSpikeBall.lean').read_text()
contact=Path(sys.argv[1]).resolve()
weapon=Path(sys.argv[2]).resolve()
mutants={
 'contact-wrong-damage':('OriginalAngryBones.contactNpc enemy.toCombatNpc enemy.body.damage body health defense pool rng','OriginalAngryBones.contactNpc enemy.toCombatNpc (enemy.body.damage - 1) body health defense pool rng','contact'),
 'contact-ignore-immunity':('OriginalAngryBones.contactNpc enemy.toCombatNpc enemy.body.damage body health defense pool rng','OriginalAngryBones.contactNpc enemy.toCombatNpc enemy.body.damage body { health with immune := false } defense pool rng','contact'),
 'contact-no-blood-allocation':('OriginalAngryBones.contactNpc enemy.toCombatNpc enemy.body.damage body health defense pool rng','OriginalAngryBones.contactNpc enemy.toCombatNpc enemy.body.damage body health defense { pool with capacity := 0 } rng','contact'),
 'contact-spurious-status-roll':('OriginalAngryBones.contactNpc enemy.toCombatNpc enemy.body.damage body health defense pool rng','let (_,random) := rng.next 0 3\n  OriginalAngryBones.contactNpc enemy.toCombatNpc enemy.body.damage body health defense pool random','contact'),
 'weapon-ignore-invulnerability':('dontTakeDamage := true','dontTakeDamage := false','weapon'),
}
results=[]
for name,(old,new,kind) in mutants.items():
 assert source.count(old)==1,(name,source.count(old))
 home=root/'interaction-mutants'/name;target=home/'Lean4Terria';target.mkdir(parents=True,exist_ok=True)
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
 run=subprocess.run(['lean','--run',str(root/('ContactReplay.lean' if kind=='contact' else 'WeaponReplay.lean')),str(contact if kind=='contact' else weapon)],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
 (home/'replay.log').write_text(run.stdout+run.stderr)
 failure=next((s for s in (run.stdout+run.stderr).splitlines() if s.startswith('uncaught exception:')),None)
 assert run.returncode!=0 and failure,(name,run.returncode,run.stdout[-1000:],run.stderr[-1000:])
 results.append(dict(name=name,kind=kind,compiled=True,detected=True,firstDifference=failure))
 (root/'interaction-mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
 print('DETECTED',name,failure[:220],flush=True)
print('PASS all',len(results),'compiled NPC70 contact/weapon negative controls',flush=True)
