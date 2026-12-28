"""Assertions over observed complete vanilla Player.Update timelines, not a Lean Session replay."""
from pathlib import Path
import json,struct
r=Path(__file__).resolve().parent
runs={
 'water-place-right':'run-y_right_click-vhkpccmd',
 'water':'run-audit_water-_su9okf6',
 'peace':'run-audit_peace-540njirg',
 'shadow':'run-audit_shadow-y_ntfhn2',
 'cursor':'run-audit_cursor_first-jcork9_o',
 'range':'run-audit_range-w6l_43nh',
 'moving':'run-audit_moving-k74i5vbq',
}
data={k:json.loads((r/v/'native.json').read_text()) for k,v in runs.items()}
for name,d in data.items():
 integrity=json.loads((r/runs[name]/'input-integrity.json').read_text());assert integrity['before']==integrity['after']
 assert d['rows'][-1]['count']['ItemCheck']==len(d['rows'])
 assert d['rows'][-1]['count']['LookForTiles']==len(d['rows'])
 assert d['rows'][-1]['count']['UpdateReleaseTile']==len(d['rows'])
 assert d['rows'][-1]['count']['TileUseSound']==0

def row(name,tick):return data[name]['rows'][tick-1]
def changes(name):return [(q['tick'],c[7]) for q in data[name]['rows'] for c in q['tilesChanged'] if c[2] in (49,372,646)]
assert changes('water-place-right')==[(7,0),(33,18),(46,0),(59,18)]
assert row('water-place-right',7)['player']['noThrow']==0
assert row('water-place-right',8)['player']['noThrow']==2
assert [row('water-place-right',t)['player']['_quickGrappleCooldown'] for t in (33,34,35,36)]==[3,2,1,0]
for name in ('water','peace','shadow'):
 assert changes(name)==[(3,18),(10,0),(22,18)]
 for tick in (17,18,19):
  q=row(name,tick)['player'];assert not q['controlUseTile'] and not q['releaseUseTile'] and q['noThrow']==2
 assert row(name,20)['player']['tileInteractAttempted'] and not row(name,20)['player']['releaseUseTile']
 assert row(name,21)['player']['releaseUseTile']
assert changes('cursor')==[(21,18)]
q=row('cursor',3);assert q['count']['DropSelectedItem']==1 and q['player']['mouseItem'][0:2]==[0,0]
assert q['player']['phase']['DropBefore']['noThrow']==0 and q['player']['phase']['LookAfter']['noThrow']==2
q=row('cursor',21);assert q['count']['DropSelectedItem']==1 and q['player']['mouseItem'][0:2]==[9,3]
assert q['player']['phase']['DropBefore']['noThrow']==2 and q['player']['phase']['DropAfter']['noThrow']==1
assert row('cursor',25)['player']['noThrow']==1 and row('cursor',26)['player']['noThrow']==0
assert row('cursor',28)['count']['DropSelectedItem']==2 and row('cursor',28)['player']['mouseItem'][0:2]==[0,0]
assert [t for t,frame in changes('range')]==[5,13,21,29]
q=row('moving',9)['player'];tofloat=lambda bits:struct.unpack('<f',struct.pack('<I',bits&0xffffffff))[0]
old=tofloat(q['phase']['LookBefore']['PositionXBits']);new=tofloat(q['position'][0]);assert old==51935.67578125 and new==51936.234375
assert int(old/16)-5==3240 and int(new/16)-5==3241 and q['noThrow']==2
assert row('moving',10)['player']['noThrow']==0
result=dict(runs=runs,completePlayerUpdates=sum(len(d['rows']) for d in data.values()),wholeTimelines=len(data),
            scope='Observed full vanilla Player.Update and world phases; this is not an independent Lean full-Session replay',
            movingCounterexample=dict(tick=9,beforeLookX=old,endUpdateX=new,targetTileX=3240,noThrow=2))
(r/'whole-audit-results.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS',result['wholeTimelines'],'whole native timelines /',result['completePlayerUpdates'],'Player.Update calls; frame schedules, UI release, cursor-drop timing, reach edges, early cooldown and movement-order counterexamples')
