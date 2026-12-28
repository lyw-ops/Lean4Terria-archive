from pathlib import Path
import hashlib,json,subprocess
root=Path(__file__).resolve().parent;base=Path.cwd()
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def write(name,data):(root/name).write_text(json.dumps(data,indent=2)+'\n')
stats=json.loads((root/'native-statistics.json').read_text());frozen=json.loads((root/'frozen-build/receipt.json').read_text());controls=json.loads((root/'controls/results.json').read_text())
assert len(controls)==21 and all(c['compiled']and c['linked']and c['returncode']!=0 for c in controls)
assert 'PASS 21 formal hurt sound/blood mutants compiled, linked and runtime rejected' in (root/'controls.log').read_text()
positive=(root/'frozen-build/replay.log').read_text();assert 'uncaught exception:'not in positive
for required in ['BLOOD 17 pass / 0 fail; 84 GetAlpha/GetColor pairs','PASS 507 whole original PlayHurtSound/Legacy calls','PASS 230 whole original Hurt calls','PASS stoned-on: 150 independent Hurt/sound/Dust/text/draw ticks']:assert required in positive
for path,h in frozen['formalSources'].items():assert sha(base/path)==h,path
for x in frozen['sourceAndArtifactInputs']:assert sha(root/'frozen-build'/x['frozen'])==x['sha256'],x
assert sha(root/'frozen-build/bin/hurt-effects-replay')==frozen['binarySha256']
assert sha(root/'frozen-build/link.rsp')==frozen['rspSha256']
for path,h in stats['formalSources'].items():assert sha(base/path)==h,path
for c in controls:
 for path,h in stats['formalSources'].items():
  if path!=c['mutatedFormalSource']:assert c['sourceSha256'][path]==h,(c['name'],path)
guards=[]
for p in sorted(root.glob('*/input-integrity.json')):
 d=json.loads(p.read_text());assert d['before']==d['after'],str(p);guards.append({'path':str(p.relative_to(root)),'sha256':sha(p),'unchanged':True})
source='d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0'
assert sha(root/'blood-sg1o_2sq/Terraria.exe')==source
assert sha(root/'hurt-q2x50h6l/vanilla-Terraria.exe')==source
parity=json.loads((root/'hurt-q2x50h6l/whole-method-parity.json').read_text());assert len(parity)==8
assert 'ALL_AUDIO_METHOD_PARITY=56' in (root/'fna-audio-original.il').read_text()
summary={'status':'RELEASE','owner':'/root/scene_metrics_clock','formalSources':stats['formalSources'],'actualFrozenBuildReceipt':'frozen-build/receipt.json','frozenBuildReceiptSha256':sha(root/'frozen-build/receipt.json'),'frozenBinarySha256':frozen['binarySha256'],'nativeStatistics':stats,'finalFormalCompiledLinkedRuntimeNegatives':21,'controls':'controls/results.json','controlsComparisonProgram':'Replay.controls-baseline.lean','finalPositiveProgram':'Replay.lean (adds exact raw HP stage check; same final two formal module sources)','callerMethodParityCount':8,'officialVsRecordingTemplateAudioMethodParityCount':56,'guardReceipts':guards,'rawLifeBoundary':'prefix-life-boundary.json; old OriginalPlayerHurtText left frozen for Root/Claude','sharedFilesChangedByThisWorker':False,'scope':'ordinary client method execution with declared no-device/no-GPU resource projections, not whole desktop/GUI/listening/local KillMe','handoff':'Root/Claude owns integration; this worker stops, no appended Codex task'}
write('RELEASE.json',summary);write('audit-results.json',summary)
manifest=[]
for p in sorted(root.rglob('*')):
 if not p.is_file()or p==root/'sha256-manifest.json':continue
 assert not p.is_symlink(),str(p)
 manifest.append({'path':str(p.relative_to(root)),'bytes':p.stat().st_size,'sha256':sha(p)})
write('sha256-manifest.json',manifest)
print('RELEASE',len(manifest),'files; manifest SHA256',sha(root/'sha256-manifest.json'))
print('frozen receipt SHA256',sha(root/'frozen-build/receipt.json'))
print('frozen binary SHA256',frozen['binarySha256'])
print(json.dumps(stats['formalSources'],indent=2))
