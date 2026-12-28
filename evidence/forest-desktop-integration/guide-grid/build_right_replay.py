from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'.lake/forest-desktop-integration/guide-grid'
d=json.load(open(OUT/'right-native.json'));f=d['flat']
def stack(tag):
    t,n=f[tag+'.type'],f[tag+'.stack']
    return '-' if t<=0 or n<=0 else f'{t}:{n}:{f.get(tag+".prefix",0)}:{int(f.get(tag+".favorited",False))}'
rows=[]
for fr in d['frames']:
    t=fr['tag']; inv=lambda phase: ','.join(stack(f'{t}.{phase}.inv{k}') for k in range(58))
    postguide='-' if f[t+'.out.guideItem.type']==0 else f'{f[t+".out.guideItem.type"]}:{f[t+".out.guideItem.stack"]}:0:0'
    postmouse='-' if f[t+'.out.mouseItem.type']==0 else f'{f[t+".out.mouseItem.type"]}:{f[t+".out.mouseItem.stack"]}:0:0'
    rows.append(' '.join(['bridge',t,stack(t+'.pre.guide'),stack(t+'.pre.mouse'),inv('pre'),str(f[t+'.pre.stackSplit']),str(f[t+'.pre.stackDelay']),str(int(f[t+'.pre._preventCraftingBecauseClickWasUsedToChangeFocusedRecipe'])),postguide,postmouse,inv('post'),str(f[t+'.out.stackSplit']),str(int(fr['right'])),str(int(fr['shift'])),str(f[t+'.out.guideObject']),str(int(fr['rightRelease']))]))
p=OUT/'right-cases/grid.txt';p.write_text('\n'.join(rows)+'\n'+p.read_text())
s=(ROOT/'.lake/original-forest-guide-grid/1.4.5.8/replay/GridLayout.lean').read_text()
s=s.replace('import Lean4Terria.OriginalForestGuideCraftGridLayout','import Lean4Terria.OriginalDesktopGuideGrid')
s=s.replace('def main (args', '''def parseStack (s : String) : Option Lean4Terria.OriginalItems.Stack := do
  let [t, n, p, f] := s.splitOn ":" | none
  return { item := (nat t).toUInt16, count := nat n, prefixId := (nat p).toUInt8, favorite := f == "1" }

def parseInventory (s : String) : Lean4Terria.OriginalItems.Inventory :=
  ((s.splitOn ",").map parseStack).toArray

def main (args''')
s=s.replace('  let mut alphaChecks := 0','  let mut bridgeCases : Std.HashMap String (Array String) := {}\n  let mut alphaChecks := 0')
s=s.replace('    | ["tex", n, w, h] =>', '    | "bridge" :: tag :: fields => bridgeCases := bridgeCases.insert tag fields.toArray\n    | ["tex", n, w, h] =>')
s=s.replace('      match frame cat st inp with', '''      let m := bridgeCases.getD tag #[]
      let crafting : Lean4Terria.OriginalForestGuideCrafting.State := {
        guideItem := parseStack (m.getD 0 "-"), mouseItem := parseStack (m.getD 1 "-")
        inventory := parseInventory (m.getD 2 "-"), guideToken := inp.guideObject.natAbs
        stackSplit := nat (m.getD 3 "0"), stackDelay := nat (m.getD 4 "0"), preventCraft := m.getD 5 "0" == "1"
        focusRecipe := if inp.guide.isNone && inp.available.isEmpty then 0 else st.focusRecipe }
      let material := Lean4Terria.OriginalForestGuideCrafting.materialTable Lean4Terria.OriginalRecipeCatalog.catalog
      let result : Except String (State × Output) := do
        let fr ← Lean4Terria.OriginalDesktopGuideGrid.advance cat st crafting inp
          { left := inp.mouseLeft, leftRelease := inp.mouseLeftRelease, right := m.getD 10 "0" == "1", rightRelease := m.getD 13 "1" == "1", shift := m.getD 11 "0" == "1" }
          (fun t => material[t]?.getD false)
        let expectedGuide := parseStack (m.getD 6 "-")
        let expectedMouse := parseStack (m.getD 7 "-")
        let expectedInv := parseInventory (m.getD 8 "-")
        if fr.crafting.guideItem != expectedGuide then throw s!"guide {repr fr.crafting.guideItem} vs {repr expectedGuide}"
        if fr.crafting.mouseItem != expectedMouse then throw s!"cursor {repr fr.crafting.mouseItem} vs {repr expectedMouse}"
        if fr.crafting.inventory != expectedInv then throw "inventory differs"
        if fr.crafting.stackSplit != nat (m.getD 9 "0") then throw s!"stackSplit {fr.crafting.stackSplit} vs {m.getD 9 "0"}"
        let changed := int (m.getD 12 "0") != inp.guideObject
        if (fr.crafting.guideToken != crafting.guideToken) != changed then throw s!"guide object identity changed {fr.crafting.guideToken != crafting.guideToken} vs {changed}"
        pure (fr.grid, fr.output)
      match result with''')
(OUT/'RightReplay.lean').write_text(s)
