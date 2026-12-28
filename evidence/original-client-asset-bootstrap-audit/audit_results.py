"""Validate this audit's resource units and report the explicit desktop/server boundary."""
from pathlib import Path
import json,hashlib
base=Path(__file__).resolve().parent
positive='bootstrap-b37gac5h'
negative={'missing-repository':'bootstrap-puv8v7pl','unloaded-assets':'bootstrap-2fjm7__8','missing-filters':'bootstrap-1c9hvjld'}
data=json.loads((base/positive/'native.json').read_text());assert data['dedServ'] is False and data['success'] and len(data['selections'])==160
assert all(q['state']=='Loaded' and q['declared'] and all(v>0 for v in q['size']) for q in data['selections'])
assert data['filterResult']['updates']==64 and data['filterResult']['error'] is None and not any(data['filterResult']['before']+data['filterResult']['after'])
c=data['captureResult'];assert c['dedServ'] is False and not c['getterPatched'] and not c['fullCameraConstructorInvoked']
assert len(c['queries'])==64 and not any(c['queries']) and c['activeCounterexample'] and c['inactiveAfter'] is False
parity=[]
for p in sorted((base/positive/'parity-cil').glob('desktop-*.cil')):
 q=p.with_name('server-'+p.name[len('desktop-'):]);same=p.read_bytes()==q.read_bytes();parity.append({'method':p.name[len('desktop-'):],'exact':same,'desktopSHA':hashlib.sha256(p.read_bytes()).hexdigest(),'serverSHA':hashlib.sha256(q.read_bytes()).hexdigest()})
assert len(parity)==16 and sum(p['exact'] for p in parity)==15
assert [p['method'] for p in parity if not p['exact']]==['CaptureManager..ctor-0.cil']
for name,run in negative.items():
 d=json.loads((base/run/'native.json').read_text())
 if name=='missing-repository':assert not d['success'] and 'NullReferenceException' in d['error']
 if name=='unloaded-assets':assert d['success'] and len(d['selections'])==160 and all(not s['declared'] and s['state']=='NotLoaded' for s in d['selections'])
 if name=='missing-filters':assert d['success'] and d['filterResult']['updates']==0 and 'MissingEffectException' in d['filterResult']['error']
for run in [positive,*negative.values()]:
 d=json.loads((base/run/'input-integrity.json').read_text());assert d['before']==d['after']
result={'positive':positive,'profile_selections':160,'full_DD2_UpdateTime_calls':64,'raw_capture_getter_queries':64,'active_settings_counterexample':True,'CIL_parity':parity,'negative_fixtures':negative,'world_pipeline_replay_owned_by':'/root/mana_heat','scope':'Desktop original methods with metadata-only texture fixtures and explicit managed inactive camera projection, not GPU startup or a complete desktop world replay.'}
(base/'audit-results.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS 160 native profile selections / 64 full inactive DD2.UpdateTime / 64 original capture getters + active counterexample; 3 negative fixtures; 15/16 exact CIL (documented graphics getter constructor difference)')
