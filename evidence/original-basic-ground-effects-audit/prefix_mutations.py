"""Compile and link each isolated prefix mutant before requiring runtime detection."""
from pathlib import Path
import hashlib,json,subprocess,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import prefix_build
source=prefix_build.REPO/'Lean4Terria/OriginalTileHitEffects.lean'
text=source.read_text()
core=root/'prefix-ilph47o2/native.json'
wide=root/'ground-prefix-6wnj5s82/native.json'
changes=[
 ('dirt-not-supported','core',[('| 0 | 60 => some 0','| 60 => some 0')]),
 ('stone-plays-dig','core',[('#[1,6,7,8,9,22,25,37,38,56,58,166,167,168,169,204]','#[6,7,8,9,22,25,37,38,56,58,166,167,168,169,204]')]),
 ('tink-draws-random-pitch','core',[('if tink then (0,random) else random.next (-10) 11','if false then (0,random) else random.next (-10) 11')]),
 ('tink-nonzero-pitch','core',[('if tink then (0,random) else random.next (-10) 11','if tink then (1,random) else random.next (-10) 11')]),
 ('tink-always-variant-zero','core',[('variation := variation.toNat','variation := if tink then 0 else variation.toNat')]),
 ('grass-fixed-dirt-dust','core',[('some (.choose 2 0 2)','some (.fixed 0)')]),
 ('choice-once-per-hit','core',[
  ('    let (kind, random) := choice.sample result.random','    let random := result.random'),
  ('  for _ in [:dustAmount tile fail] do','  let (kind, random) := choice.sample result.random\n  result := {result with random}\n  for _ in [:dustAmount tile fail] do')]),
 ('allocation-ignores-choice-rng','core',[('OriginalHeldItemLight.newDust result.pool request random','OriginalHeldItemLight.newDust result.pool request result.random')]),
 ('gated-skips-choice','core',[('choice.sample result.random','if result.pool.enabled then choice.sample result.random else (0,result.random)')]),
 ('full-pool-skips-choice','core',[('choice.sample result.random','if result.pool.occupied.all (fun v => v) then (0,result.random) else choice.sample result.random')]),
 ('moss-break-count-ten','wide',[('#[534,536,539,625]','#[]')]),
 ('iron-wrong-dust','core',[('| 6 => some 8','| 6 => some 7')]),
 ('ash-grass-bound-two','wide',[('some (.choose 6 36 237)','some (.choose 2 36 237)')]),
 ('reject-painted-ground','wide',[('  let id ← tile.id','  if tile.tilePaint != 0 then none else\n  let id ← tile.id')]),
 ('discard-pool-reservations','core',[('return {result with pool := {result.pool with enabled}}','return {result with pool := pool}')]),
 ('stop-drops-also-skips-dust','core',[('  let enabled := pool.enabled','  if context.stopDrops then return result\n  let enabled := pool.enabled')]),
 ('effect-only-plays-sound','core',[('if !context.effectOnly && !context.stopDrops','if true && !context.stopDrops')]),
 ('snow-wrongly-accepted-as-dig','wide',[('| 70 => some 17','| 70 => some 17\n    | 147 => some 51')]),
]
results=[]
for name,data,edits in changes:
 changed=text
 for old,new in edits:
  assert changed.count(old)==1,(name,old,changed.count(old))
  changed=changed.replace(old,new)
 out=root/'prefix-mutations'/name
 out.mkdir(parents=True,exist_ok=False)
 mutation=out/source.name;mutation.write_text(changed)
 ok,binary=prefix_build.build(out,mutation,replay='PrefixReplay')
 if not ok:raise RuntimeError(name+' compilation/link failure, not a detection: '+binary)
 p=subprocess.run([binary,str(core if data=='core' else wide)],capture_output=True,text=True,timeout=90)
 output=p.stdout+p.stderr;(out/'runtime.log').write_text(output)
 if p.returncode==0 or 'uncaught exception:' not in output:
  raise RuntimeError(name+' failed to reach runtime assertion: '+output)
 results.append(dict(name=name,compiled=True,linked=True,detected=True,exitCode=p.returncode,productionSHA256=hashlib.sha256(source.read_bytes()).hexdigest(),native=str(core if data=='core' else wide),firstFailure=next(line for line in output.splitlines() if 'uncaught exception:' in line)))
 (root/'prefix-mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
 print(name,'COMPILED / LINKED / DETECTED',flush=True)
print('PASS',len(results),'compiled/linked runtime negative controls',flush=True)
