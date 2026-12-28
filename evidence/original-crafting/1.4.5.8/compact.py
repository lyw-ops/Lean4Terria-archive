import json,sys
from pathlib import Path
probe,out=map(Path,sys.argv[1:])
def read(name):
  return json.loads((probe/'work'/f'{name}.json').read_text())['ticks']
supported={299,300,939,973,974,1014}
rows=[]
def rule(name,case,select):
    rows.append(dict(file=name,case=case,results=[(t['t'],t['availableRecipe']) for t in select(read(case))]))
craft=[]
for name in ('flow_minimal','craft_cross_slot','craft_mouse_stack','craft_mouse_full'):
    for t in read(name):
        c=t['craft_hover']
        if c is None or not t['keys'] or t['mouseItem']==t['mouseItem_after_draw']:
            continue
        r=t['availableRecipe'][c]
        if r not in supported:continue
        if t['mouseItem_after_draw'][1] <= t['mouseItem'][1]: continue
        craft.append(dict(name=name, frame=t['t'], recipe=r,
            slots=[x for x in t['inventory'] if x[0]<50 and x[2]>0],
            after=[x for x in t['inventory_after_draw'] if x[0]<50 and x[2]>0],
            cursor=t['mouseItem'], cursorAfter=t['mouseItem_after_draw'],
            pos=[int(x,16) for x in t['pos_bits']]))
flow=read('flow_minimal')
place=next(t for t in flow if t['phase']=='place_bench' and any(v[-1].startswith('18@') for v in t['tiles_changed'].values()))
empty=[list(map(int,k.split(','))) for t in flow if t['phase']=='chop' for k,v in t['tiles_changed'].items() if v[-1]=='.' and v[0].startswith('5@')]
out.write_text(json.dumps(dict(craft=craft,place=dict(
    pos=[int(x,16) for x in place['pos_bits']],target=place['tileTarget'],
    reset=empty,timing=[place['itemAnimation'],place['itemTime']],
    tiles=[[int(v) for v in k.split(',')]+[int(v) for v in s[-1].split('@')[1].split(',')]
         for k,s in place['tiles_changed'].items() if s[-1].startswith('18@')]))))
