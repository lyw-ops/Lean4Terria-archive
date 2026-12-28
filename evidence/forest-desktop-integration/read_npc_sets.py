import sys
from pathlib import Path
sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent / 'desktop-load'
sys.path.insert(0, str(root))
from capture_opening import CStream, run_host, RESOURCES, OSX, regidx, regval, sf2reg
p = root / 'npc-sets'
p.mkdir(exist_ok=True)
s = CStream()
s.info()
s.setf('Main', 'dedServ', 'bool', True)
s.new_main()
s.callstatic('Terraria.Lang','InitializeLegacyLocalization')
s.callmain('Initialize')
for kind in (1, 22, 37, 46, 74, 297, 316):
 for field,typ in [('DangerDetectRange','i32'),('VeryPrettySafe','i32'),('PrettySafe','i32'),('AttackType','i32'),('TakesDamageFromHostilesWithoutBeingFriendly','bool')]:
  if field == 'VeryPrettySafe': continue
  sf2reg(s, 'Terraria.ID.NPCID+Sets', field)
  regidx(s, kind)
  regval(s, f'{kind}.{field}', typ)
from plrlib import HOST
(p/'npc-sets.save'/'Players').mkdir(parents=True, exist_ok=True)
data, log, ok = run_host(HOST, OSX, p, 'npc-sets', s.end(), check=False)
if not ok: raise RuntimeError(log[-3000:])
for key, value in s.decode(data):
 print(key, value)
