"""Private causal experiment: suppress full-mana effects during active item use.

The vanilla target's actual ManaV2 value is recorded by the native observer.
No production source or pre-existing evidence is modified.
"""
from pathlib import Path
import json
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build

build.MODULE='OriginalPlayerLiquidHealth'
module_edits=[
 ('def Health.advanceMana (h : Health) (stillOrGrappling regenBuff : Bool) (rng : Rng) : Health × Rng :=',
  'def Health.advanceMana (h : Health) (stillOrGrappling regenBuff : Bool) (rng : Rng)\n    (isUsingItem : Bool := false) : Health × Rng :='),
 ('if full then rng.skip 5 else rng)',
  'if full then (if isUsingItem then rng else rng.skip 5) else rng)'),
]
session_edits=[
 ('  let (health, rng) := health.advanceMana (body.isConsideredStandingStill || body.hasGrapple) manaBuff rng',
  '  let (health, rng) := health.advanceMana (body.isConsideredStandingStill || body.hasGrapple) manaBuff rng\n    (isUsingItem := state.itemUse.itemAnimation > 0)'),
]
Path(__file__).with_name('fix-edits.json').write_text(json.dumps(dict(module=module_edits,session=session_edits),indent=2)+'\n')
d,ok,why=build.build('fix-mana-effects',module_edits=module_edits,session_edits=session_edits)
print(d,'ok' if ok else 'FAILED: '+why)
sys.exit(0 if ok else 1)
