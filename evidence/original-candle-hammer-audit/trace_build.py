import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import build
source=Path('Lean4Terria/OriginalSession.lean').read_text()
edits=[]
helper='''private def State.auditRng (state : State) (label : String) : State :=
  if state.updateCount >= 250 && state.updateCount <= 255 then
    dbg_trace s!"AUDIT tick={state.updateCount} {label} rng={state.itemRandom.state.2} animation={state.itemUse.itemAnimation} time={state.itemUse.itemTime}"
    state
  else state

'''
anchor='private def State.updatePlayer '
edits.append((anchor,helper+anchor))
for old,label in [
 ('  if state.health.dead then\n    let (health, event) := state.health.deadFrame','after-mana-visuals'),
 ('  let state := (state.refreshInventory.beginMove input).grabItems selected','before-grab'),
 ('  let contact := state.combat.contact state.player.body state.health state.itemRandom (view := viewport)','after-grab'),
 ('  let drowning := OriginalPlayerLiquidHealth.drownCollision grid body.position body.width body.height','after-contact'),
 ('  let player : OriginalPlayerWet.Player := ⟨state.player, { state.playerLiquid with lavaWet := lava }⟩','after-liquid'),
 ('  if health.dead then return state','after-floor-and-revolver'),
 ('  let grid := Grid.ofTerrain state.terrain OriginalTileRules.collision\n  let header := state.terrain.header\n  let world := combatWorld state grid','after-whole-player'),
]:
 assert source.count(old)==1,(label,source.count(old))
 edits.append((old,'  let state := state.auditRng "'+label+'"\n'+old))
old='      let used := state.updateSelectedItem grid selected held target bucketSplashReady mouse viewport'
edits.append((old,old+'\n      let used := used.auditRng "after-item-use"'))
old='      used.emitHeldItemLight selected viewport frame'
edits.append((old,'      (used.emitHeldItemLight selected viewport frame).auditRng "after-held-light"'))
Path(__file__).with_name('trace-edits.json').write_text(json.dumps(edits,indent=2)+'\n')
d,ok,why=build('trace-player',session_edits=edits)
print(d,'ok' if ok else 'FAILED: '+why)
sys.exit(0 if ok else 1)
