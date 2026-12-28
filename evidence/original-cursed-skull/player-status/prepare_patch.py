"""Prepare review copies only; never write shared project sources."""
from pathlib import Path
import hashlib,json,difflib
root=Path(__file__).resolve().parent
repo=root.parents[2]
files=['OriginalPlayerLiquidHealth','OriginalCursedSkull']
snapshot={}
patch=[]
for name in files:
 source=repo/'Lean4Terria'/f'{name}.lean';s=source.read_text();before=s
 snapshot[str(source.relative_to(repo))]=hashlib.sha256(source.read_bytes()).hexdigest()
 if name=='OriginalPlayerLiquidHealth':
  s=s.replace('  onFire : Bool := false\n','  /-- ResetEffects / UpdateBuffs flags for this tick, including an expiring Cursed buff. -/\n  noItems : Bool := false\n  cursed : Bool := false\n  onFire : Bool := false\n',1)
  s=s.replace('  for j in [:ty.size] do','  for j in [:ty.size - 1] do',1)
  s=s.replace('/-- `Player.DelBuff`: clear the slot, then move the live buffs down over the gaps. -/','/-- `Player.DelBuff`: clear the slot, then compact the first `maxBuffs - 1` slots.\nThe final slot is cleared when requested but is not moved by compaction. -/')
  s=s.replace('statLifeMax2 := h.statLifeMax, onFire := false, honey := false, lavaMax := 0','statLifeMax2 := h.statLifeMax, onFire := false, honey := false, lavaMax := 0, noItems := false, cursed := false')
  s=s.replace('      if h.buffType[i]! == onFireBuff then','      if h.buffType[i]! == 23 then h := { h with noItems := true, cursed := true }\n      if h.buffType[i]! == onFireBuff then',1)
 else:
  start=s.index('      -- Native DelBuff compacts only the first maxBuffs - 1 entries.')
  end=s.index('\n    | none => health',start)
  s=s[:start]+'      (health.delBuff index).addBuff cursedBuff 240'+s[end:]
 if s==before:raise RuntimeError(name+' unchanged')
 target=root/'proposed'/'Lean4Terria'/source.name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(s)
 patch.extend(difflib.unified_diff(before.splitlines(True),s.splitlines(True),fromfile='a/Lean4Terria/'+source.name,tofile='b/Lean4Terria/'+source.name))
(root/'Health.patch').write_text(''.join(patch));(root/'health-source-snapshot.json').write_text(json.dumps(snapshot,indent=2)+'\n')
