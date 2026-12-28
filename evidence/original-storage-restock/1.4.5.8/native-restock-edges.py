from pathlib import Path
import json,sys
from uilib import *
out=Path(sys.argv[1])
cases=[
    ('raw_ammo_without_ammo_slot', [(20,27,9999)], [(0,27,5)], 'Item.ammo flag allows a new main slot; Acorn cannot enter the ammo slots.'),
    ('gel_empty_ammo_slot', [(20,23,9999)], [(0,23,4)], 'Restock allows held gel to open a new ammo slot.'),
    ('append_new_partial', [(20,40,9999)], [(0,40,1),(1,40,9999),(2,40,5)], 'Newly allocated ammo slots join the partial list.'),
]
for name,inventory,container,doc in cases:
    row=run_button(open_dresser21,'root_restock_'+name,inventory,container,3,doc)
    row.pop('res')
    assert row['player_chest']==21 and row['inventory_open'],row
    (out/f'restock_{name}.json').write_text(json.dumps(row,indent=2)+'\n')
    print(name,row['inventory_after'],row['container_after'])
