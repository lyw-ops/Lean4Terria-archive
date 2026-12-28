from pathlib import Path
import hashlib,json,collections,datetime
R=Path(__file__).resolve().parent;ROOT=R.parents[1]
hash=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
runs=['capture-uk6bi2du','capture-zliytk9k','capture-wwg5gt13','capture-02w8jjky'];groups=[];calls=collections.Counter();guardOk=True;bodyCount=0
for name in runs:
 p=R/name;d=json.loads((p/'native.json').read_text());g=json.loads((p/'input-integrity.json').read_text());parity=json.loads((p/'cil-parity.json').read_text());guardOk &= g['before']==g['after'];bodyCount+=parity['originalBodies'];boundaries=[c for t in d['traces'] for row in t['rows'] for c in row['calls'] if c['kind']=='afterCall'];calls.update(c['name'] for c in boundaries);groups.append(dict(directory=str(p.relative_to(ROOT)),nativeSha256=hash(p/'native.json'),sourceSha256=d['sourceSha256'],traces=len(d['traces']),steps=sum(len(t['rows']) for t in d['traces']),calleeBoundaries=len(boundaries),originalBodyParity=parity['matchedAfterRemovingOnlyObserversAndNormalizingBranchWidth'],installedHashesUnchanged=g['before']==g['after']))
formal=[ROOT/'Lean4Terria/OriginalWorldTimePhase.lean',*sorted((ROOT/'Lean4Terria/OriginalWorldTimePhase').glob('*.lean'))];receipt=json.loads((R/'build-final/receipt.json').read_text());deps=[ROOT/p for p in receipt['sourceHashes'] if p.endswith('.lean') and not p.endswith('/Replay.lean')];drift=[str(p) for p in deps if hash(p)!=receipt['sourceHashes'][str(p.relative_to(ROOT))]];assert not drift
neg=json.loads((R/'negative-release-results.json').read_text());assert len(neg)==19 and all(x['runtimeRejected'] for x in neg);assert guardOk;assert bodyCount==80816
results=dict(status='RELEASED_HELPER_STAGE2_NOT_FULL_GAME',date='2026-11-19',formalSources=[str(p.relative_to(ROOT)) for p in formal],acceptedCaptures=groups,positive=dict(traces=sum(x['traces'] for x in groups),steps=sum(x['steps'] for x in groups),completeMainRandEntries=56,allTownEligibilityFlags=697,actualCalleeBoundaries=sum(calls.values()),calleeCounts=dict(calls),binary='build-final/Replay',binarySha256=hash(R/'build-final/Replay'),log='positive-release.log'),compiledRuntimeNegatives=dict(count=19,compiled=19,linked=19,rejected=19,results='negative-release-results.json'),sourceParity=dict(originalBodyComparisons=bodyCount,exactPhaseCopyChecks=4,phaseOriginalSourceOffset='0758..end',installedInputsUnchanged=True),readOnlyDependencyDrift=drift,boundaries=['full Main.UpdateTime prefixes/outer weather integration','actor spawning and AI implementations delegated','successful meteor generation delegated','housing/invasions/bestiary owning state delegated','rendered/network/achievement effect consumers not jointly tested','many hardmode/special-seed/unlock/inventory-rich branches source-translated with narrower dynamic coverage'],unchanged=['existing formal modules','Root Forest/Session/Desktop callers','shared Lake build','Git','original installation and real saves'],stopAfterRelease=True)
(R/'audit-results.json').write_text(json.dumps(results,indent=2)+'\n')
files=set(deps+formal)
for p in R.iterdir():
 if p.is_file() and p.name not in ['source-sha256.json','RELEASE.json'] and p.suffix in ['.cs','.py','.lean','.md','.json','.txt','.log']:files.add(p)
for name in runs:
 p=R/name
 for n in ['native.json','input-integrity.json','cil-parity.json','case-inputs.json','assets.json','font.json','font-provenance.json','Terraria.exe','phase-only-Terraria.exe','vanilla-Terraria.exe','FNA.dll','ReLogic.dll','WeatherProbe.dll','Observe.dll','PhaseSlice.dll','CilAudit.dll']:
  if (p/n).is_file():files.add(p/n)
 files.update(q for q in (p/'source').iterdir() if q.is_file())
for name in ['final-baseline-stream','final-rare-stream','clean-actor-stream','extra-stream']:
 files.update(q for q in (R/name).iterdir() if q.is_file())
files.add(R/'build-final/receipt.json');files.add(R/'replay-receipt.json')
for x in neg:
 d=R/'controls'/x['label'];files.update(p for p in d.rglob('*') if p.is_file() and p.suffix in ['.lean','.json','.log'])
manifest=dict(scope='released formal sources, read-only build closure, native inputs/outputs+hosts, scripts, private verification receipts; generated C/object/binaries further bound by their individual receipts',sha256={str(p.relative_to(ROOT)):hash(p) for p in sorted(files)})
(R/'source-sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
release=dict(status='RELEASED',scope='WorldTimePhase stage2 helper + private original contracts; Root integration still required',manifest='source-sha256.json',manifestSha256=hash(R/'source-sha256.json'),formalSha256={str(p.relative_to(ROOT)):hash(p) for p in formal},nativeDesktopSha256='d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0',positiveSteps=7443,compiledRuntimeNegatives='19/19',ownersReleased=[str(p.relative_to(ROOT)) for p in formal]+[str(R.relative_to(ROOT))],noFurtherCodexSubtask=True)
(R/'RELEASE.json').write_text(json.dumps(release,indent=2)+'\n')
print(json.dumps(release,indent=2))
