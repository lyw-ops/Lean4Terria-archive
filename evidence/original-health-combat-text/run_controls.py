from pathlib import Path
import os,json,hashlib,subprocess,shutil,time
base=Path.cwd();root=Path(__file__).resolve().parent;poslib=root/'build/lib';posir=root/'build/ir';names=['Lean4Terria/OriginalCombatTextChannel.lean','Lean4Terria/OriginalPlayerLiquidHealth.lean'];source={n:(base/n).read_text() for n in names};H=names[1];C=names[0]
changes=[
 ('euclidean-instead-of-CIL-division',H,'h.lifeRegenCount.tdiv (-120)','h.lifeRegenCount / (-120)'),
 ('wrong-regen-color',H,'rng.combatNumber damage OriginalCombatText.lifeRegen false true','rng.combatNumber damage OriginalCombatText.lifeRegenNegative false true'),
 ('missing-regen-DOT',H,'rng.combatNumber damage OriginalCombatText.lifeRegen false true','rng.combatNumber damage OriginalCombatText.lifeRegen false false'),
 ('wrong-lava-color',H,'rng.combatNumber dmg OriginalCombatText.damagedFriendly false false','rng.combatNumber dmg OriginalCombatText.healLife false false'),
 ('incorrect-lava-DOT',H,'rng.combatNumber dmg OriginalCombatText.damagedFriendly false false','rng.combatNumber dmg OriginalCombatText.damagedFriendly false true'),
 ('skip-reconstructs-and-loses-channel',H,'return { r with stream := s, draws := r.draws + n }','return { stream := s, draws := r.draws + n }'),
 ('skip-clears-existing-boundary',H,'return { r with stream := s, draws := r.draws + n }','return { r with stream := s, draws := r.draws + n, boundary := none }'),
 ('ignoring-shared-channel',H,'match r.text with','match (none : Option OriginalCombatTextChannel.Channel) with'),
 ('discarding-updated-pool',H,'text:=some out.channel','text:=r.text'),
 ('ignoring-server-context',C,'channel.state channel.context','channel.state {channel.context with netMode:=0}'),
 ('counting-every-popup-as-two',C,'let draws := if out.created.isSome then (if dramatic then 3 else 2) else 0','let draws := 2'),
 ('font-error-fallback-to-skip',H,'| .error why => {r with boundary:=some s!"health CombatText.NewText: {why}"}','| .error _ => r.skip 2'),
 ('regen-damage-after-text-error',H,'let h := {h with statLife:=h.statLife-damage}\n  (h,rng.combatNumber damage OriginalCombatText.lifeRegen false true)','let next := rng.combatNumber damage OriginalCombatText.lifeRegen false true\n  (if next.boundary.isSome then h else {h with statLife:=h.statLife-damage},next)'),
 ('continuing-regen-after-boundary',H,'if rng.boundary.isSome then return (h,event,rng)','if false then return (h,event,rng)'),
 ('continuing-lava-after-boundary',H,'if rng.boundary.isSome then return (h,events,rng)','if false then return (h,events,rng)'),
 ('wrong-current-rectangle',C,'{rect:=channel.rect,color,text:="",dramatic,dot}','{rect:={channel.rect with x:=channel.rect.x+1},color,text:="",dramatic,dot}'),
 ('swapped-rectangle-dimensions',C,'{rect:=channel.rect,color,text:="",dramatic,dot}','{rect:={channel.rect with w:=channel.rect.h,h:=channel.rect.w},color,text:="",dramatic,dot}'),
 ('wrong-text-amount',C,'(Int32.ofInt amount) channel.measure random','(Int32.ofInt (amount+1)) channel.measure random'),
]
receipt=json.loads((root/'build-receipt.json').read_text());deps=[m for m in receipt['modules'] if m['source'] not in names];sysroot=Path(subprocess.check_output(['lean','--print-prefix'],text=True).strip());results=[]
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for index,(label,file,old,new) in enumerate(changes):
 assert source[file].count(old)==1,(label,source[file].count(old));started=time.monotonic();name=f'Mutant{index:02}';r=root/'controls'/name;src=r/'src';lib=r/'lib';ir=r/'ir';ir.mkdir(parents=True,exist_ok=True)
 for p in poslib.rglob('*'):
  if p.is_file():
   out=lib/p.relative_to(poslib);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
 for n,text in source.items():
  p=src/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text.replace(old,new) if n==file else text)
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
 result=run([binary,root/'health-m3_q1wq3/native.json'],r/'replay.log',check=False);text=(r/'replay.log').read_text();failures=[l for l in text.splitlines() if 'uncaught exception:' in l]
 assert result.returncode!=0 and failures and ': error:' not in text,(name,text[-2000:])
 item={'name':name,'label':label,'mutatedFormalSource':file,'from':old,'to':new,'compiled':True,'linked':True,'returncode':result.returncode,'firstDifference':failures[0],'sourceSha256':{n:hashfile(src/n) for n in names},'binarySha256':hashfile(binary),'commands':commands,'seconds':round(time.monotonic()-started,3)}
 (r/'receipt.json').write_text(json.dumps(item,indent=2)+'\n');results.append(item);(root/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n');print('KILLED',name,label,flush=True)
print('PASS',len(results),'formal health/channel mutants compiled, linked and runtime rejected',flush=True)
