from pathlib import Path
import json,sys
from banklib import *

out=Path(sys.argv[1])
cases=[
 ('personal_quick','QuickStack','bank',
  [(0,9,7),(10,9,5),(11,9,6),(50,9,4),(51,71,80)],
  [(1,9,9993),(3,71,34)],[]),
 ('world_deposit_coins','DepositAll',21,
  [(0,71,15),(11,9,7),(50,72,68),(53,73,2)],
  [(1,72,32),(3,71,90),(5,8,2)],[53]),
 ('world_loot_ammo_coins','LootAll',21,
  [(53,71,99),(55,40,9998)],
  [(0,23,5),(1,40,3),(2,71,55),(3,8,4)],[]),
]
results={}
for name,method,holder,inventory,container,favorited in cases:
    s=CStream()
    setup_native(s,inventory,**STAND)
    for index in favorited:
        player_reg(s);regf(s,'inventory');regidx(s,index);regsetf(s,'favorited','bool',True)
    for i,t,n in container:
        put(s,holder,i,t,n)
    if isinstance(holder,int):
        for _ in range(10): ntick(s,set(),(3218,602))
        ntick(s,{'MouseRight'},(3218,602))
        for _ in range(2): ntick(s,set(),(3218,602))
    else:
        s.setf('player','chest','i32',-2)
    def snapshot(phase):
        dump_store(s,phase,'inventory',58)
        if isinstance(holder,int): chest_dump(s,'ch_'+phase,holder,range(40))
        else: dump_store(s,phase,holder,40)
    snapshot('before')
    s.getf('chest','player','chest','i32')
    s.callm2('op','static',method,[('bool',False)] if method=='QuickStack' else [],static_type='Terraria.UI.ChestUI')
    snapshot('after')
    res,_=run_named('root_edge_'+name,s)
    idx=dict(res)['chest']
    assert idx==(holder if isinstance(holder,int) else -2),idx
    def parsed(phase):
        return dict(inventory=parse_store(res,phase,'inventory',58),
            container=parse_chest(res,'ch_'+phase)['items'] if isinstance(holder,int) else parse_store(res,phase,holder,40))
    results[name]=dict(personal=isinstance(holder,str),action=method,before=parsed('before'),after=parsed('after'))
for name,q in results.items():
    print(name,q['after'])
(out/'native-transfer-edges.json').write_text(json.dumps(results,indent=2)+'\n')
