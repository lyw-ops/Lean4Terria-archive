from pathlib import Path
import os,json,hashlib,subprocess,shutil,time
base=Path.cwd();root=Path(__file__).resolve().parent;poslib=root/'build/lib';posir=root/'build/ir';names=['Lean4Terria/OriginalNpcCombatText.lean','Lean4Terria/OriginalStarterMelee.lean','Lean4Terria/OriginalTownCombat.lean','Lean4Terria/OriginalForestGuideArrow.lean','Lean4Terria/OriginalForestBird.lean'];source={n:(base/n).read_text() for n in names};C,M,T,A,B=names
panic='  let (panic, rng) := if t.townNPC then\n      let (roll, rng) := rng.next 0 300\n      (some (300 + roll), rng)\n    else (none, rng)\n'
changes=[
 ('town-inherits-player-owner-flags',T,'{effects.text with fromPlayer := 255, fromNet := false}','effects.text'),
 ('bird-inherits-player-owner-flags',B,'let text := {text with fromPlayer := 255, fromNet := false}','let text := text'),
 ('Guide-inherits-player-owner-flags',A,'{ctx.text with legacyAvailable := ctx.combatTextAvailable, fromPlayer := 255, fromNet := false}','{ctx.text with legacyAvailable := ctx.combatTextAvailable}'),
 ('friendly-uses-hostile-color',C,'if friendly then','if false then'),
 ('ignoring-fromNet-color',C,'else if fromNet then','else if false then'),
 ('critical-dramatic-disabled',C,'crit false random with','false false random with'),
 ('incorrect-DOT-text',C,'crit false random with','crit true random with'),
 ('pre-defense-amount',M,'n.lifeMax dmg num crit rng','n.lifeMax dmg dmg crit rng'),
 ('wrong-current-body-x',M,'⟨n.rect.x, n.rect.y, n.rect.w, n.rect.h⟩','⟨n.rect.x+1, n.rect.y, n.rect.w, n.rect.h⟩'),
 ('missing-9999-owner255-gate',C,'(inputDamage ≥ 9999 && s.fromPlayer == 255)','false'),
 ('missing-lifeMax1-gate',C,'lifeMax ≤ 1','false'),
 ('incorrect-9999-local-owner-gate',C,'inputDamage ≥ 9999 && s.fromPlayer == 255','inputDamage ≥ 9999'),
 ('static-skip-instead-of-real-pool',C,'match s.channel with','match (none : Option OriginalCombatTextChannel.Channel) with'),
 ('discarding-new-shared-pool',C,'channel := some out.channel','channel := s.channel'),
 ('ignoring-server-gate',C,'({channel with rect}).number','({channel with rect,context:={channel.context with netMode:=0}}).number'),
 ('swallowing-font-error',C,'| .error why => return ({s with boundary := some s!"NPC CombatText.NewText: {why}"}, random)','| .error _ => return (s, random)'),
 ('damage-continues-after-font-boundary',M,'  if text.boundary.isSome then\n    {npc := n, damage := num, rolled := dmg, crit, died := false, random := rng, text}','  if false then\n    {npc := n, damage := num, rolled := dmg, crit, died := false, random := rng, text}'),
 ('town-panic-before-text',T,None,None),
 ('ItemCheck-loses-result-pool',M,"      text := text'","      text := text"),
 ('stab-does-not-thread-each-hit-pool',M,'    text := st.text','    text := text'),
 ('Guide-arrow-ignores-input-channel',A,'false afterDamageVar step.text','false afterDamageVar'),
 ('bird-contact-ignores-input-channel',B,'false random text','false random'),
 ('font-error-calls-hit-effects',M,'if strike.text.boundary.isSome then ({index, strike}, strike.random) else','if false then ({index, strike}, strike.random) else'),
]
receipt=json.loads((root/'build-receipt.json').read_text());deps=[m for m in receipt['modules'] if m['source'] not in names];sysroot=Path(subprocess.check_output(['lean','--print-prefix'],text=True).strip());results=[]
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for index,(label,file,old,new) in enumerate(changes):
 assert old is None or source[file].count(old)==1,(label,source[file].count(old));started=time.monotonic();name=f'Mutant{index:02}';r=root/'controls-fixed-owners'/name;src=r/'src';lib=r/'lib';ir=r/'ir';ir.mkdir(parents=True,exist_ok=True)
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
 result=run([binary,root/'npc-text-cpz4of3h/native.json',root/'npc-text-iarpm4lq/native.json',root/'npc-text-l1t5ksfe/native.json'],r/'replay.log',check=False);text=(r/'replay.log').read_text();failures=[l for l in text.splitlines() if 'uncaught exception:' in l]
 assert result.returncode!=0 and failures and ': error:' not in text,(name,text[-2000:])
 item={'name':name,'label':label,'mutatedFormalSource':file,'from':old,'to':new,'compiled':True,'linked':True,'returncode':result.returncode,'firstDifference':failures[0],'sourceSha256':{n:hashfile(src/n) for n in names},'binarySha256':hashfile(binary),'commands':commands,'seconds':round(time.monotonic()-started,3)}
 (r/'receipt.json').write_text(json.dumps(item,indent=2)+'\n');results.append(item);(root/'controls-fixed-owners/results.json').write_text(json.dumps(results,indent=2)+'\n');print('KILLED',name,label,flush=True)
print('PASS',len(results),'formal NPC owner/channel mutants compiled, linked and runtime rejected',flush=True)
