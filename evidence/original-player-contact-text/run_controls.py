"""Compile/link altered formal modules privately, then require runtime rejection."""
from pathlib import Path
import os,json,hashlib,subprocess,time,shutil

BASE=Path.cwd();ROOT=Path(__file__).resolve().parent
SOURCE=BASE/'Lean4Terria/OriginalPlayerHurtText.lean';text=SOURCE.read_text()
receipt=json.loads((ROOT/'build-receipt.json').read_text())
deps=[ROOT/m['object'] for m in receipt['modules'] if m['module']!='Lean4Terria.OriginalPlayerHurtText']
datasets=[ROOT/'health-xnci9ald/native.json',ROOT/'health-b_melyhv/native.json',ROOT/'health-d6trt0mz/native.json']
changes=[
 ('wrong-friendly-color','else OriginalCombatText.damagedFriendly','else OriginalCombatText.healLife'),
 ('wrong-critical-color','then OriginalCombatText.damagedFriendlyCrit','then OriginalCombatText.healMana'),
 ('wrong-DOT','channel.number amount color crit false random','channel.number amount color crit true random'),
 ('missing-critical-font-and-third-draw','channel.number amount color crit false random','channel.number amount color false false random'),
 ('wrong-popup-amount','channel.number amount color crit false random','channel.number (amount+1) color crit false random'),
 ('ignores-real-shared-pool','if let some channel := text then','if let some channel := (none : Option Channel) then'),
 ('discards-allocated-shared-slot','text:=some out.channel','text:=text'),
 ('invented-dead-Hurt-gate','if input.immune then return initial','if input.immune || input.dead then return initial'),
 ('missing-god-mode-gate','if input.creativeGodMode then return initial','if false then return initial'),
 ('wrong-classic-defense','| .classic => 0.5','| .classic => 1'),
 ('doubles-critical-player-damage','actualDamage input.damage input.defense','actualDamage (input.damage*(if input.crit then 2 else 1)) input.defense'),
 ('missing-blood-prefix-sample','let random := out.random.sample.2','let random := out.random'),
 ('missing-real-NewDust','out.pool.create request random','(out.pool,(none : Option DustParticle),random)'),
 ('wrong-blood-loop-count','Float.ofInt input.lifeMax * 100','Float.ofInt input.lifeMax * 50'),
 ('wrong-blood-speed','single (2*input.hitDirection)','single (3*input.hitDirection)'),
 ('wrong-stoned-dust','if input.stoned then 1 else 5','if input.stoned then 5 else 5'),
 ('drops-font-error-boundary','boundary:=some s!"Player.Hurt CombatText.NewText: {why}"','boundary:=none'),
]
sysroot=Path(subprocess.check_output(['lean','--print-prefix'],text=True).strip())
results=[];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for index,(label,old,new) in enumerate(changes):
 assert text.count(old)==1,(label,text.count(old))
 start=time.monotonic();root=ROOT/'controls'/f'Mutant{index:02}';src=root/'src';lib=root/'lib';ir=root/'ir'
 
 for source in (ROOT/'build/lib').rglob('*'):
  if source.is_file():
   dest=lib/source.relative_to(ROOT/'build/lib');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
 path=src/'Lean4Terria/OriginalPlayerHurtText.lean';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text.replace(old,new))
 out=lib/'Lean4Terria/OriginalPlayerHurtText.olean';out.parent.mkdir(parents=True,exist_ok=True);ir.mkdir(parents=True,exist_ok=True)
 env=os.environ.copy();env['LEAN_PATH']=str(lib);env.pop('LEAN_CC',None)
 commands=[]
 def run(cmd,name,cwd=BASE,check=True):
  commands.append([str(s) for s in cmd])
  with (root/name).open('w') as log:r=subprocess.run([str(s) for s in cmd],cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=120)
  if check and r.returncode:raise RuntimeError('compile/link failure is not a negative control: '+label+' '+name)
  return r
 c=ir/'Hurt.c';obj=ir/'Hurt.o';replay=ir/'Replay.c';binary=root/'replay'
 run(['lean','-o',out,'-c',c,path],'module-lean.log',src)
 run(['leanc','-O2','-c',c,'-o',obj],'module-c.log')
 run(['lean','-o',lib/'Replay.olean','-c',replay,ROOT/'Replay.lean'],'replay-lean.log')
 run(['leanc','-O2','-leanshared',replay,*deps,obj,'-Wl,-rpath,'+str(sysroot/'lib/lean'),'-o',binary],'link.log')
 difference=None;tested=[]
 for k,data in enumerate(datasets):
  r=run([binary,data],f'runtime{k}.log',check=False);log=(root/f'runtime{k}.log').read_text();tested.append(str(data.relative_to(ROOT)))
  if r.returncode:
   lines=[l for l in log.splitlines() if 'uncaught exception:' in l]
   assert lines and ': error:' not in log,(label,log[-2000:])
   difference=lines[0];break
 assert difference is not None,'mutant survived: '+label
 item=dict(name=root.name,label=label,compiled=True,linked=True,runtimeRejected=True,firstDifference=difference,
           sourceSha256=sha(path),binarySha256=sha(binary),tested=tested,commands=commands,seconds=round(time.monotonic()-start,3))
 (root/'receipt.json').write_text(json.dumps(item,indent=2)+'\n');results.append(item)
 (ROOT/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n')
 print('KILLED',root.name,label,flush=True)
print('PASS',len(results),'compiled linked formal-source mutants rejected at runtime',flush=True)
