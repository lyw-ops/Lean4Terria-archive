from pathlib import Path
import os,subprocess,json
HERE=Path(__file__).resolve().parent
REPO=HERE.parent.parent
base=HERE/'lib/Lean4Terria'
changes={
 'missing_failed_prefix':('OriginalBankMining','world := w.prefix cell.x cell.y true, hits := if damage == 0 then cache else cache.prune grid','world := w, hits := if damage == 0 then cache else cache.prune grid',1),
 'lost_chest_bank_bridge':('OriginalChestMining','let bw : OriginalBankMining.World := { terrain := w.terrain, items := w.items, random := w.random, effects := w.effects }','let bw : OriginalBankMining.World := { terrain := w.terrain, items := w.items, random := w.random }',1),
 'missing_hammer_dig':('OriginalHammerForeground','  digSound x y\n','  pure ()\n',2),
 'ignored_effect_only':('OriginalTileHitRuntime','{state.context with effectOnly} state.pool random','state.context state.pool random',1),
}
results=[]
for name,(mod,old,new,count) in changes.items():
 out=HERE/'mutations'/name;ns=out/'lib/Lean4Terria';ns.mkdir(parents=True,exist_ok=True)
 for f in base.iterdir():
  if f.name!=mod+'.olean' and not (ns/f.name).exists() and not (ns/f.name).is_symlink():(ns/f.name).symlink_to(f.resolve())
 source=(REPO/'Lean4Terria'/f'{mod}.lean').read_text();assert source.count(old)==count
 target=out/f'{mod}.lean';target.write_text(source.replace(old,new))
 env=dict(os.environ,LEAN_PATH=str(out/'lib')+':'+str(REPO/'.lake/build/lib/lean'))
 with (out/'compile.log').open('w') as log:
  compile=subprocess.run(['lean','-o',str(ns/(mod+'.olean')),str(target)],cwd=REPO,env=env,stdout=log,stderr=subprocess.STDOUT)
 assert compile.returncode==0,(name,'compile failed; not detection')
 with (out/'runtime.log').open('w') as log:
  run=subprocess.run(['lean','--run',str(HERE/'IntegrationChecks.lean')],cwd=REPO,env=env,stdout=log,stderr=subprocess.STDOUT)
 reason=(out/'runtime.log').read_text().strip()
 assert run.returncode!=0 and 'uncaught exception:' in reason,(name,'not assertion detection',reason)
 results.append(dict(name=name,compiled=True,exit=run.returncode,reason=reason))
 (HERE/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
 print('REJECTED',name,reason,flush=True)
print('PASS',len(results),'private compiled-module runtime negative controls',flush=True)
