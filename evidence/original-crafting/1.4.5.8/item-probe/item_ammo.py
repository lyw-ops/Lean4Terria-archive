from plrlib import *
s = PlrStream()
host_base(s)
s.new_player()
for i in range(1, 6196):
    s.callm('set', 'item0', 'SetDefaults', [('i32', i), ('null', None)])
    s.callm2(str(i), 'item0', 'FitsAmmoSlot', [], 'bool')
result, _ = run_named('defaults_ammo', s)
assert len([v for k, v in result if k.isdigit()]) == 6195
values = [int(k) for k, v in result if k.isdigit() and v['ret']]
with open(os.path.join(HERE, 'ammo-items.json'), 'w') as f:
    json.dump(values, f)
print(len(values))
