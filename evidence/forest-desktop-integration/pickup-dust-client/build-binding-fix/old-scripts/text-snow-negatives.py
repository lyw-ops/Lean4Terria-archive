from pathlib import Path
import hashlib,json,os,subprocess,sys
ROOT=Path.cwd();HERE=ROOT/'.lake/forest-desktop-integration/pickup-dust-client';OUT=HERE/'text-snow-caller-negatives';OUT.mkdir(exist_ok=False)
receipt=json.loads((HERE/'pickup-slot-order-bound-build/receipt.json').read_text());rsp=(HERE/'build/Replay.rsp').read_text()
traces=HERE/'client-replay-20261119-131210-73052';snow=HERE/'client-replay-20261119-125655-69002'
source=(ROOT/'Lean4Terria/OriginalSession.lean').read_text();old=(HERE/'all-text-bound-build/source/Lean4Terria/OriginalSession.lean').read_text()
a='private def State.grabItems';b='private def State.refreshInventory'
def body(s):return s[s.index(a):s.index(b)]
cases=[
 ('collect-later-slots-before-font-error','OriginalSession',body(source),body(old),'pickup_font_error',traces),
 ('lose-player-shared-pool','OriginalSession','texts := (rng.text.map (·.state)).getD state.combat.texts','texts := state.combat.texts','pickup_text_99',traces),
 ('lose-npc-shared-pool','OriginalCombat','texts := (text.channel.map (·.state)).getD state.texts','texts := state.texts','npc_text_99',traces),
 ('discard-snow-frame-variant','OriginalBankMining','w.frameNumbers.insert (cx.toNat,cy.toNat) number.toNat','w.frameNumbers.insert (cx.toNat,cy.toNat) 0','client_pick_snow',snow)]
results=[];env=dict(os.environ,LEAN_CC='/usr/bin/clang')
for name,module,old,new,pattern,traceDir in cases:
 file='Lean4Terria/'+module+'.lean';base=(ROOT/file).read_text();digest=hashlib.sha256(base.encode()).hexdigest();assert digest==receipt['bindings'][file],(file,'base drift')
 assert base.count(old)==1,(name,base.count(old));d=OUT/name;(d/'src/Lean4Terria').mkdir(parents=True);src=d/'src'/file;src.write_text(base.replace(old,new,1))
 obj=d/(module+'.o');c=d/(module+'.c');exe=d/'replay';original=str(ROOT/('.lake/build/ir/Lean4Terria/'+module+'.c.o.export'));assert rsp.count(original)==1;response=d/'Replay.rsp';response.write_text(rsp.replace(original,str(obj),1));setup=ROOT/('.lake/build/ir/Lean4Terria/'+module+'.setup.json')
 cmds=[['lake','env','lean','--setup',str(setup),'-c',str(c),'-o',str(d/(module+'.olean')),str(src)],['lake','env','leanc','-O3','-c',str(c),'-o',str(obj),'-mmacosx-version-min=15.0'],['lake','env','leanc','-o',str(exe),'@'+str(response),'-mmacosx-version-min=15.0']]
 built=True
 for i,cmd in enumerate(cmds):
  with (d/f'build-{i}.log').open('w') as log:r=subprocess.run(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
  if r.returncode:built=False;break
 row={'name':name,'module':file,'baseSourceSha256':digest,'mutantSourceSha256':hashlib.sha256(src.read_bytes()).hexdigest(),'compiledAndLinked':built,'commands':cmds}
 if built:
  matches=sorted(traceDir.glob('run-'+pattern+'*-declared.json'));assert len(matches)==1,(name,matches)
  trace=matches[0];data=json.loads(trace.read_text());runs=json.loads((traceDir/'results.json').read_text());run=next(Path(t['run']) for t in runs if t['scenario']==data['scenario']);assert (run/'world.wld').is_file()
  with (d/'runtime.log').open('w') as log:r=subprocess.run([str(exe),str(run/'world.wld'),str(trace)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
  output=(d/'runtime.log').read_text();row.update(exitCode=r.returncode,firstDifference=output.splitlines()[0] if output else '',detected=r.returncode!=0 and 'MISMATCH' in output,executableSha256=hashlib.sha256(exe.read_bytes()).hexdigest(),trace=str(trace))
 else:row['detected']=False
 results.append(row);(OUT/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(name,built,row['detected'],row.get('firstDifference',''),flush=True)
assert all(r['compiledAndLinked'] and r['detected'] for r in results),results
