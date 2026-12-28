"""Compile/link single mutations of the actual formal CombatText module."""
from pathlib import Path
import os,json,hashlib,subprocess,shutil,time
base=Path.cwd();root=Path(__file__).resolve().parent;source=Path('Lean4Terria/OriginalCombatText.lean').read_text();poslib=root/'build/lib';posir=root/'build/ir'
changes=[
 ('full-pool-off-by-one','core','slot ≥ capacity then','slot > capacity then'),
 ('missing-server-gate','core','context.netMode == 2','context.netMode == 3'),
 ('always-fresh-pooled-velocity','core','if context.noPooling then ({} : Entry) else state.slots.getD slot {}','({} : Entry)'),
 ('ignoring-NoPooling','core','if context.noPooling then ({} : Entry)','if false then ({} : Entry)'),
 ('wrong-dramatic-font','core','measure input.dramatic input.text','measure false input.text'),
 ('skipping-overwritten-gravity-Y-draw','core','let (yRoll,random) := random.next (-halfH) (halfH+1)','let (yRoll,random) := if context.gravity == -1 then (0,random) else random.next (-halfH) (halfH+1)'),
 ('missing-dramatic-random','core','let (roll,next) := random.next (-25) 26','let (roll,next) := (0,random)'),
 ('flipping-DOT-with-gravity','core','velocity := {entry.velocity with y := -4},lifeTime:=40','velocity := {entry.velocity with y := if context.gravity == -1 then 4 else -4},lifeTime:=40'),
 ('single-crit-Y-damping','core','entry.velocity.y * 0.92 * 0.92','entry.velocity.y * 0.92'),
 ('wrong-DOT-acceleration','core','entry.velocity.y + 0.15','entry.velocity.y + 0.10'),
 ('moving-before-damping','core','position := ⟨entry.position.x+velocity.x,entry.position.y+velocity.y⟩','position := ⟨entry.position.x+entry.velocity.x,entry.position.y+entry.velocity.y⟩'),
 ('late-lifetime-fade','core','if entry.lifeTime ≤ 0 then','if entry.lifeTime < 0 then'),
 ('wrong-alpha-turn','core','entry.alpha.toFloat ≤ 0.6','entry.alpha.toFloat ≤ 0.5'),
 ('missing-crit-after-fade-write','core','scale:=entry.scale+0.07','scale:=entry.scale'),
 ('clearAll-resets-inactive-fields','core','state.slots.map fun entry => {entry with active:=false}','state.slots.map fun _ => ({} : Entry)'),
 ('wrong-physical-pool-count','core','def capacity : Nat := 100','def capacity : Nat := 99'),
 ('wrong-DOT-scale-cap','core','if entry.scale.toFloat > 0.8 then entry := {entry with scale:=0.8}','if entry.scale.toFloat > 0.9 then entry := {entry with scale:=0.9}'),
 ('outline-used-for-foreground','draw','(0,0,foreground) ]','(0,0,outline) ]'),
 ('normal-font-for-critical-draw','draw','let font := if entry.crit then fonts.critical else fonts.normal','let font := fonts.normal'),
 ('missing-one-outline-pass','draw','#[ ((-1 : Float32),(0 : Float32),outline), (1,0,outline),','#[ ((1 : Float32),(0 : Float32),outline),'),
 ('ignoring-draw-rotation','draw','color entry.rotation origin entry.scale','color 0 origin entry.scale'),
 ('ignoring-draw-gravity','draw','let py := if context.gravity == -1 then','let py := if false then'),
 ('wrong-outline-intensity','draw','let outlineFactor := ratio*entry.alpha*0.3','let outlineFactor := ratio*entry.alpha*0.4'),
 ('codepoints-instead-of-UTF16','draw','if n < 65536 then units.push n\n    else (units.push (55296+(n-65536)/1024)).push (56320+(n-65536)%1024)','units.push n'),
 ('unrotated-origin-translation','draw','let m41 := ((tx*cos+ty*(-sin))+0)+0','let m41 := tx'),
]
sysroot=Path(subprocess.check_output(['lean','--print-prefix'],text=True).strip());results=[]
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for k,(label,target,old,new) in enumerate(changes):
 assert source.count(old)==1,(label,source.count(old))
 started=time.monotonic();name=f'Mutant{k:02}';r=root/'controls'/name;src=r/'src';lib=r/'lib';ir=r/'ir';ir.mkdir(parents=True,exist_ok=True)
 for dep in poslib.rglob('*'):
  if dep.is_file():
   p=lib/dep.relative_to(poslib);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(dep,p)
 module=src/'Lean4Terria/OriginalCombatText.lean';module.parent.mkdir(parents=True,exist_ok=True);module.write_text(source.replace(old,new))
 env=os.environ.copy();env['LEAN_PATH']=str(lib);env.pop('LEAN_CC',None);commands=[]
 def run(cmd,log,cwd=base,check=True):
  commands.append([str(v) for v in cmd])
  with log.open('w') as f:p=subprocess.run([str(v) for v in cmd],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=120)
  if check and p.returncode:raise RuntimeError('compile/link failure is NOT a killed mutant: '+name+' '+str(log))
  return p
 c=ir/'OriginalCombatText.c';obj=ir/'OriginalCombatText.o'
 run(['lean','-o',lib/'Lean4Terria/OriginalCombatText.olean','-c',c,module],r/'module-lean.log',src)
 run(['leanc','-O2','-c',c,'-o',obj],r/'module-c.log')
 replay=root/('Replay.lean' if target=='core' else 'ReplayDraw.lean');replayC=ir/'Replay.c'
 run(['lean','-o',lib/'ControlReplay.olean','-c',replayC,replay],r/'replay-lean.log')
 binary=r/'replay';run(['leanc','-O2','-leanshared',replayC,posir/'Lean4Terria/UnifiedRandom.o',posir/'Lean4Terria/OriginalForestChatLayout.o',obj,'-Wl,-rpath,'+str(sysroot/'lib/lean'),'-o',binary],r/'replay-link.log')
 native=root/('text-ebojbkan/native.json' if target=='core' else 'text-5vcbi_ra/native.json')
 executed=run([binary,native],r/'replay.log',check=False)
 lines=(r/'replay.log').read_text().splitlines();failures=[l for l in lines if 'uncaught exception:' in l]
 assert executed.returncode!=0 and failures and not any(': error:' in l for l in lines),(name,lines[-10:])
 row={'name':name,'label':label,'target':target,'from':old,'to':new,'compiled':True,'linked':True,'returncode':executed.returncode,'firstDifference':failures[0],'sourceSha256':hashfile(module),'binarySha256':hashfile(binary),'commands':commands,'seconds':round(time.monotonic()-started,3)}
 (r/'receipt.json').write_text(json.dumps(row,indent=2)+'\n');results.append(row);(root/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n')
 print('KILLED',name,label,flush=True)
print('PASS',len(results),'formal mutations compiled, linked and runtime rejected',flush=True)
