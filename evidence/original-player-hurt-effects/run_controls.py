from pathlib import Path
import os,json,hashlib,subprocess,shutil,time
base=Path.cwd();root=Path(__file__).resolve().parent;poslib=root/'build/lib';posir=root/'build/ir';names=['Lean4Terria/OriginalPlayerHurtEffects.lean','Lean4Terria/OriginalBloodDust.lean'];source={n:(base/n).read_text() for n in names};H,B=names
pitchBlock=source[H][source[H].index('  if request.typeId == 42 then\n'):source[H].index('  let some (volume,pan) := volumePan')]
volumeLine='  let some (volume,pan) := volumePan ctx request | return {state,random,request:=some request}\n'
variationLine='  let (variation,random) := if request.typeId == 42 then (0,random) else random.next 0 3\n'
changes=[
 ('male-routed-to-female',H,'if voice.voiceVariant == 1 then return some {typeId:=1,x,y,pitchOffset}','if voice.voiceVariant == 1 then return some {typeId:=20,x,y,pitchOffset}'),
 ('female-wrong-original-asset',H,'s!"Sounds/Female_Hit_{variation}"','s!"Sounds/Player_Hit_{variation}"'),
 ('extra-Main-pitch-sample',H,'  let (pitch,random) := if request.typeId == 0','  let random := if request.typeId == 1 || request.typeId == 20 then random.sample.2 else random\n  let (pitch,random) := if request.typeId == 0'),
 ('variation-before-audibility-gate',H,volumeLine+variationLine,variationLine+volumeLine),
 ('no-Stop-for-old-instance',H,'let stoppedRef := if request.typeId == 42 then none else (state.slots.find? (fun p => p.1==key)).map (·.2)','let stoppedRef := (none : Option Nat)'),
 ('Default3-stops-old-overlapping-instance',H,'if request.typeId == 42 then none else (state.slots.find?','if false then none else (state.slots.find?'),
 ('Default3-uses-Main-instead-of-independent-RNG',H,'let (sample,next) := pitchRandom.sample','let (sample,next) := random.sample'),
 ('Default3-independent-pitch-after-backend-gate',H,pitchBlock+volumeLine,volumeLine+pitchBlock),
 ('algebraically-simplified-remap-rounding',H,'  let t := clamp 0 1 ((offset - (-1)) / (1 - (-1)))\n  (-0.7 : Float32) + (0.7 - (-0.7)) * t','  clamp (-0.7) 0.7 (offset * 0.7)'),
 ('override1-incorrectly-applies-voice-pitch',H,'if voice.voiceOverride == 1 then return some {typeId:=1,x,y}','if voice.voiceOverride == 1 then return some {typeId:=1,x,y,pitchOffset:=voicePitch voice.voicePitchOffset}'),
 ('lost-Default3-volume-scale',H,'volume:=volume*request.volumeScale','volume:=volume'),
 ('all-players-treated-as-global-local',H,'voice.whoAmI == voice.myPlayer','true'),
 ('audioOff-gate-ignored',H,'!ctx.audioSupported','false'),
 ('silent-voice4-incorrect-male-fallback',H,'  return none\n\nprivate def volumePan','  return some {typeId:=1,x,y,pitchOffset}\n\nprivate def volumePan'),
 ('missing-blood5-noGravity-extra-shrink',B,'particle.request.typeId == 5 && particle.noGravity','false'),
 ('double-blood5-extra-shrink',B,'scale := particle.scale - 0.04','scale := particle.scale - 0.08'),
 ('physical-slots-above-budget-survive',B,'else if p.slot < drawBudget then advance p view else none','else advance p view'),
 ('opaque-black-survives-draw',B,'if base != 0x000000ff then live := live.push p','if true then live := live.push p'),
 ('opaque-black-removed-before-final-sprite',B,'      sprites := sprites.push (pose base)','      if base == 0x000000ff then continue\n      sprites := sprites.push (pose base)'),
 ('draw-viewport-cull-ignored',B,'else if pixel p.position.x < x0+w && x0 < pixel p.position.x+4 &&\n        pixel p.position.y < y0+h && y0 < pixel p.position.y+4 then','else if true then'),
 ('wrong-GetAlpha-light-alpha',B,'particle.drawColors light','particle.drawColors (light &&& 0xffffff00)'),
]
receipt=json.loads((root/'build-receipt.json').read_text());deps=[m for m in receipt['modules'] if m['source'] not in names];sysroot=Path(subprocess.check_output(['lean','--print-prefix'],text=True).strip());results=[]
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for index,(label,file,old,new) in enumerate(changes):
 assert old is None or source[file].count(old)==1,(label,source[file].count(old));started=time.monotonic();name=f'Mutant{index:02}';r=root/'controls'/name;src=r/'src';lib=r/'lib';ir=r/'ir';ir.mkdir(parents=True,exist_ok=True)
 for p in poslib.rglob('*'):
  if p.is_file():
   out=lib/p.relative_to(poslib);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
 for n,text in source.items():
  p=src/n;p.parent.mkdir(parents=True,exist_ok=True);
  if n==file:
   if old is None:
    assert text.count(panic)==1
    text=text.replace(panic,'').replace('  let strike := OriginalStarterMelee.strikeNpcWithText',panic+'  let strike := OriginalStarterMelee.strikeNpcWithText',1)
   else:text=text.replace(old,new)
  p.write_text(text)
 env=os.environ.copy();env['LEAN_PATH']=str(lib);env.pop('LEAN_CC',None);commands=[]
 def run(cmd,log,cwd=base,check=True):
  commands.append([str(x) for x in cmd])
  with log.open('w') as f:p=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=120)
  if check and p.returncode:raise RuntimeError('compile failure is not a negative: '+name+' '+str(log))
  return p
 objects=[]
 for n in names:
  stem=Path(n).stem;p=src/n;c=ir/(stem+'.c');obj=ir/(stem+'.o');out=lib/Path(n).with_suffix('.olean')
  run(['lean','-o',out,'-c',c,p],r/(stem+'-lean.log'),src);run(['leanc','-O2','-c',c,'-o',obj],r/(stem+'-c.log'));objects.append(obj)
 c=ir/'Replay.c';run(['lean','-o',lib/'ControlReplay.olean','-c',c,root/'Replay.lean'],r/'replay-lean.log')
 binary=r/'replay';run(['leanc','-O2','-leanshared',c,*[root/m['object'] for m in deps],*objects,'-Wl,-rpath,'+str(sysroot/'lib/lean'),'-o',binary],r/'replay-link.log')
 result=run([binary,root/'blood-sg1o_2sq/native.json',root/'hurt-q2x50h6l/native.json'],r/'replay.log',check=False);text=(r/'replay.log').read_text();failures=[l for l in text.splitlines() if 'uncaught exception:' in l]
 assert result.returncode!=0 and failures and ': error:' not in text,(name,text[-2000:])
 item={'name':name,'label':label,'mutatedFormalSource':file,'from':old,'to':new,'compiled':True,'linked':True,'returncode':result.returncode,'firstDifference':failures[0],'sourceSha256':{n:hashfile(src/n) for n in names},'binarySha256':hashfile(binary),'commands':commands,'seconds':round(time.monotonic()-started,3)}
 (r/'receipt.json').write_text(json.dumps(item,indent=2)+'\n');results.append(item);(root/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n');print('KILLED',name,label,flush=True)
print('PASS',len(results),'formal hurt sound/blood mutants compiled, linked and runtime rejected',flush=True)
