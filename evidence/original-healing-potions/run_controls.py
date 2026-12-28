"""Compiled negative controls: mutate the formal module, compile+link a replay in a private dir, expect a runtime rejection."""
from pathlib import Path
import os,json,hashlib,subprocess,shutil,time,sys
base=Path(__file__).resolve().parents[2];root=Path(__file__).resolve().parent
name_='Lean4Terria/OriginalHealingPotions.lean';source=(base/name_).read_text()
native=Path((root/'FINAL-NATIVE.txt').read_text().strip()).resolve()
C=[
 ('heal-tie-prefers-later','if d > best then (some ref, d)','if d ≥ best then (some ref, d)'),
 ('restoration-bonus-20','let d1 := d0 + 30','let d1 := d0 + 20'),
 ('nonneg-best-allows-equal','else if d < best && d ≥ 0 then','else if d ≤ best && d ≥ 0 then'),
 ('restoration-wrong-item','if slot.type == 227 && d0 < 0 then','if slot.type == 226 && d0 < 0 then'),
 ('heal-ignores-sickness','if p.health.statLife == p.health.statLifeMax2 || p.potionDelay > 0 then return none\'','if p.health.statLife == p.health.statLifeMax2 then return none\''),
 ('mana-ignores-potion-flag','(p.potionDelay == 0 || !info.potion)','(p.potionDelay == 0)'),
 ('void-bag-wrong-item','p.inventory[i]!.type == 4131','p.inventory[i]!.type == 4130'),
 ('strange-brew-range','rng.stream.next 2400 4201','rng.stream.next 2400 4200'),
 ('pstone-ignored','if p.pStone then delay := (Float32.ofInt d','if false then delay := (Float32.ofInt d'),
 ('restoration-delay-for-126-dropped','else if type == 227 || type == 126 then delay := p.restorationDelayTime','else if type == 227 then delay := p.restorationDelayTime'),
 ('mana-sick-cap','if type == 94 then 600','if type == 94 then 500'),
 ('last-stack-not-removed','if stack > 0 then { slot with stack } else {}','if stack > 1 then { slot with stack } else { slot with stack }'),
 ('achievement-without-breath-gate','type == 126 && p.health.breath == 0','type == 126'),
 ('mushroom-sound','| 5 => { healLife := 15, potion := true, soundStyle := 2 }','| 5 => { healLife := 15, potion := true, soundStyle := 3 }'),
 ('strange-brew-immunity-240','let seconds : Int := if !(f > 0.1) then 240','let seconds : Int := if !(f > 0.1) then 120'),
 ('no-noItems-gate','!p.health.noItems','true'),
 ('mana-heat-seconds','else if type == 500 then (0.10000000149011612, 20)','else if type == 500 then (0.10000000149011612, 10)'),
 ('tick-ignores-pstone-times','potionDelayTime := scale potionDelayBase','potionDelayTime := potionDelayBase'),
 ('ccd-ignores-stone','p.frozen || p.webbed || p.stoned','p.frozen || p.webbed'),
 ('addbuff-search-from-zero','i ≥ first && h.buffType[i]! == 0','i ≥ 0 && h.buffType[i]! == 0'),
 ('hunger-not-reset','if hunger then p := resetHunger p','if false then p := resetHunger p'),
 ('tick-no-buff21-mirror','if hh.buffType[i]! == 21 then potionDelay := hh.buffTime[i]!','if false then potionDelay := hh.buffTime[i]!'),
 ('text-rect-swapped','p.width, p.height⟩\n\n/-- `CombatText.NewText(body','p.height, p.width⟩\n\n/-- `CombatText.NewText(body'),
 ('mana-delay-gate-dropped','if p.manaPotionDelay > 0 then return none\'','if false then return none\''),
 ('effect-order-text-before-buff','    s := s.addBuff 94 manaSickTime\n    p := s.player\n    effects := s.effects\n    (rng, effects) := emitText p rng effects OriginalCombatText.healMana healMana','    (rng, effects) := emitText p rng effects OriginalCombatText.healMana healMana\n    s := s.addBuff 94 manaSickTime\n    p := s.player\n    effects := effects ++ s.effects.extract effects.size s.effects.size'),
 ('life-clamp-removed','if h.statLife > h.statLifeMax2 then h := { h with statLife := h.statLifeMax2 }','pure ()'),
]
receipt=json.loads((root/'build-receipt.json').read_text());deps=[m for m in receipt['modules'] if m['module']!='Lean4Terria.OriginalHealingPotions']
sysroot=Path(subprocess.check_output(['lean','--print-prefix'],text=True).strip());results=[];hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for index,(label,old,new) in enumerate(C):
 count=source.count(old);name=f'Mutant{index:02}';r=root/'controls'/name
 if count!=1:
  results.append({'name':name,'label':label,'status':'PATTERN-NOT-UNIQUE','count':count});print('SKIP',name,label,count,flush=True);continue
 src=r/'src';lib=r/'lib';ir=r/'ir';ir.mkdir(parents=True,exist_ok=True);(src/'Lean4Terria').mkdir(parents=True,exist_ok=True)
 for p in (root/'build/lib').rglob('*'):
  if p.is_file():
   out=lib/p.relative_to(root/'build/lib');out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
 (src/name_).write_text(source.replace(old,new))
 env=os.environ.copy();env['LEAN_PATH']=str(lib);env.pop('LEAN_CC',None)
 def run(cmd,log,check=True,cwd=base):
  with log.open('w') as f:p=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=900)
  if check and p.returncode:raise RuntimeError('compile failure is not a negative: '+name+' '+str(log))
  return p
 try:
  c=ir/'M.c';obj=ir/'M.o'
  run(['lean','-o',lib/'Lean4Terria/OriginalHealingPotions.olean','-c',c,name_],r/'lean.log',cwd=src);run(['leanc','-O2','-c',c,'-o',obj],r/'c.log')
  binary=r/'replay';run(['leanc','-O2',root/'build/ir/Replay.c',*[root/m['object'] for m in deps],obj,'-o',binary],r/'link.log')
 except RuntimeError as e:
  results.append({'name':name,'label':label,'status':'BUILD-FAILED','detail':str(e)});print('BUILD-FAILED',name,label,flush=True);(root/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n');continue
 result=run([binary,native],r/'replay.log',check=False);text=(r/'replay.log').read_text();fails=[l for l in text.splitlines() if 'uncaught exception:' in l]
 status='DETECTED' if result.returncode!=0 and fails else 'SURVIVED'
 results.append({'name':name,'label':label,'status':status,'from':old,'to':new,'returncode':result.returncode,'firstDifference':fails[0][:300] if fails else None,'mutantSourceSha256':hashfile(src/name_),'binarySha256':hashfile(binary)})
 print(status,name,label,flush=True);(root/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n')
print('DONE',sum(r['status']=='DETECTED' for r in results),'detected of',len(results),flush=True)
