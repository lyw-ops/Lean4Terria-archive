from pathlib import Path
import hashlib,json,shutil
root=Path(__file__).resolve().parent;base=Path.cwd()
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def write(name,data): (root/name).write_text(json.dumps(data,indent=2)+'\n')
controls=json.loads((root/'controls-final/results.json').read_text())
assert len(controls)==23
assert all(c['compiled'] and c['linked'] and c['returncode']!=0 and c['firstDifference'].startswith('uncaught exception:') for c in controls)
assert 'PASS 23 formal NPC owner/channel mutants compiled, linked and runtime rejected' in (root/'controls-final.log').read_text()
positive=(root/'formal-replay.log').read_text()
assert 'uncaught exception:' not in positive
assert 'PASS 1536 full original owner calls; 750 continuous ticks; 64 legacy checks' in positive
assert 'PASS 96 full original owner calls; 300 continuous ticks;' in positive
assert 'PASS 96 full original owner calls; 0 continuous ticks;' in positive
assert 'PASS public sword/ItemCheck/stab/Guide/bird channels' in positive
build=json.loads((root/'build-receipt.json').read_text());stats=json.loads((root/'native-statistics.json').read_text())
for m in build['modules']:
 p=base/m['source'];assert sha(p)==m['sha256'],str(p)
 out=root/'tested-source'/m['source'];out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
for name,h in stats['formal_sources'].items():assert sha(base/name)==h,(name,h,sha(base/name))
for name,h in stats['frozen_imports'].items():assert sha(base/name)==h,(name,h,sha(base/name))
guards=[]
for p in sorted(root.glob('npc-text-*/input-integrity.json')):
 d=json.loads(p.read_text());assert d['before']==d['after'];guards.append({'path':str(p.relative_to(root)),'sha256':sha(p),'unchanged':True})
assert len(guards)==5
owned=[]
for m in build['modules']:
 if m['source'] not in stats['formal_sources']:continue
 rel=Path(m['source']).with_suffix('');c=root/'build/ir'/rel.with_suffix('.c');obj=root/m['object'];o=root/m['olean'];owned.append({'source':m['source'],'sourceSha256':m['sha256'],'cSha256':sha(c),'objectSha256':sha(obj),'oleanSha256':sha(o)})
for c in controls:
 c['replaySourceSha256']=sha(root/'Replay.lean')
 name=c['name'];write('controls-final/'+name+'/receipt.json',c)
write('controls-final/results.json',controls)
summary={'status':'RELEASE','sourceOwner':'/root/scene_metrics_clock','sources':stats['formal_sources'],'frozenUnmodifiedImports':stats['frozen_imports'],'formalCompiledModules':len(build['modules']),'formalOwnedArtifacts':owned,'positiveReplaySourceSha256':sha(root/'Replay.lean'),'positiveBinarySha256':sha(root/'build/bin/npc-combat-text-replay'),'completeOriginalInvocationAttempts':1728,'completedCalls':1584,'expectedFontExceptions':144,'continuousTicks':1050,'otherOwnerAttempts':98,'legacyComparisons':64,'finalCompiledLinkedRuntimeNegatives':23,'finalControlLabels':[x['label']for x in controls],'guards':guards,'notIntegratedByThisWorker':['OriginalCombat','Session','Desktop','OriginalForestGuide bridge'],'knownBoundaries':['ordinary nonfatal Classic NPC native scope; no realLife/RedHat/special bosses','native offviewport HitEffect gate, not visible dust allocation','whole NPC.Update and native loot/death not validated here','bird immune255 is a distinct existing Root follow-up, never reuse local-player Actor immunity','font errors stop at explicit boundary; existing unported Guide death remains error']}
write('RELEASE.json',summary);write('audit-results.json',summary)
p=root/'REPORT.md';s=p.read_text();a=s.index('Status:');z=s.index('\n\n',a);s=s[:a]+'Status: **RELEASE**. The five formal files are handed back to Root; this worker will not edit them further. Final exact source/artifact hashes are in RELEASE.json; all evidence is covered by sha256-manifest.json.'+s[z:]
s=s.replace('Private compilation built 33 project modules', 'Final candidate: **23 distinct formal-source mutations successfully compiled and linked, then failed at runtime on real-data or public-caller comparisons**. They cover fixed-owner inheritance, friendly/fromNet/crit/DOT color and flags, final damage amount/current body, both strike gates, real pool vs static samples, discarded pool/server gate/font fallback/continued damage, town panic before text, and every owner propagation path. Each negative has an exact first difference and binary/source hashes in controls-final/results.json. No compile or link failure is counted.\n\nPrivate compilation built 33 project modules')
p.write_text(s)
manifest=[]
for p in sorted(root.rglob('*')):
 if not p.is_file() or p.name=='sha256-manifest.json':continue
 assert not p.is_symlink(),p
 manifest.append({'path':str(p.relative_to(root)),'bytes':p.stat().st_size,'sha256':sha(p)})
write('sha256-manifest.json',manifest)
print('RELEASE',len(manifest),'files; manifest SHA256',sha(root/'sha256-manifest.json'))
print(json.dumps(summary['sources'],indent=2))
