"""Generate Lean4Terria/OriginalLiquid/Objects.lean from ../out/death_tables.json (runtime tables)."""
import json, os
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "death_tables.json")))
def arr(xs): 
    xs = list(xs); lines = []
    for i in range(0, len(xs), 24): lines.append(", ".join(map(str, xs[i:i + 24])))
    return "#[" + ",\n    ".join(lines) + "]"
ws = {int(k): v for k, v in d["waterDeath_by_style"].items()}
ls = {int(k): v for k, v in d["lavaDeath_by_style"].items()}
src = '''import Lean4Terria.OriginalLiquid.Tree
import Lean4Terria.OriginalLiquid.Piles
import Lean4Terria.OriginalLiquid.Plants

/-!
# Tiles destroyed by liquid (`TileObjectData.CheckWaterDeath` / `CheckLavaDeath`)

`Liquid.AddWater` (outside loading) and `WorldGen.WaterCheck` kill an active tile when
`CheckLavaDeath` (lava) or `CheckWaterDeath` (water, honey, shimmer) holds: the tile's
`TileObjectData` for its style, or `Main.tileWaterDeath` / `tileLavaDeath` when it has none or uses the
global checks. The tables below were read from the initialized 1.4.5.8 runtime for every type and
styles 0–31 (`.lake/original-liquid/integration/out/death_tables.json`). Types whose answer depends on
the style are resolved for platforms (19, style = frameY / 18), torches (4, frameY / 22) and herbs
(82, frameX / 18);
the rest are reported.

`killTile` runs `Kill.killSingleCell` (vanilla `KillTile` random calls, drops, clearing, framing) for
the single-cell tiles and `Tree.killTree` for trees (with `Tree.frameTree` as the `TileFrame` dispatch);
objects spanning several cells, vines and cacti are reported.
-/

namespace Lean4Terria.OriginalLiquid.Objects

open Lean4Terria.OriginalLiquid

private def flags (ids : Array Nat) : Array Bool :=
  ids.foldl (fun t i => t.set! i true) (Array.replicate 754 false)

/-- types every style of which dies in water / honey / shimmer -/
def waterDeathAll : Array Bool := flags
  %s

/-- types every style of which dies in lava -/
def lavaDeathAll : Array Bool := flags
  %s

/-- `Main.tileFrameImportant` -/
def frameImportant : Array Bool := flags
  %s

/-- style-dependent types: styles (0–31) that die -/
def waterDeathStyles : List (Nat × List Nat) := %s
def lavaDeathStyles : List (Nat × List Nat) := %s

def styleOf (c : Cell) : Option Nat :=
  match c.type, c.frame with
  | 19, some (_, fy) => some (fy / 18).toNat
  | 4, some (_, fy) => some (fy / 22).toNat
  | 82, some (fx, _) => some (fx / 18).toNat
  | _, _ => none

/-- `CheckLavaDeath` for lava, `CheckWaterDeath` otherwise; `none` when the style rule is not ported. -/
def liquidKills (c : Cell) : Option Bool :=
  if !c.active then some false else
  let lava := c.kind == 1
  let all := if lava then lavaDeathAll else waterDeathAll
  let styles := if lava then lavaDeathStyles else waterDeathStyles
  match styles.lookup c.type with
  | none => some (all[c.type]?.getD false)
  | some dying => (styleOf c).map (dying.contains ·)

def killTile (hk : Hooks) (env : Kill.Env) (x y : Int) : M Unit := do
  let c ← getCell x y
  if Kill.singleCell.contains c.type then Kill.killSingleCell hk env x y
  else if c.type == 5 then Tree.killTree hk env x y
  else
    note s!"KillTile({x},{y}) type {c.type} destroyed by liquid: multi-cell object / cascade not ported"

end Lean4Terria.OriginalLiquid.Objects

namespace Lean4Terria.OriginalLiquid

/-- The ported part of `TileFrame` after `AddWater`. Frame-important tiles go to `TileFrameImportant`
(here: `CheckTree` 5, `Check3x2` 186 / 187, `PlantCheck`) and stop; other tiles pass `CheckVines`
(vines) and reach `TileFrameCosmetic` — the return value. -/
def frameDispatch (hk : Hooks) (env : Kill.Env) (x y : Int) : M Bool := do
  let c ← getCell x y
  let t := c.type
  if Objects.frameImportant[t]?.getD false then
    if t == 5 then Tree.frameTree hk env x y
    else if t == 186 || t == 187 then Piles.checkPile3x2 x y
    else if Plants.plantTypes.contains t then Plants.plantCheck hk env x y
    return false
  if Plants.vineTypes.contains t then return (← Plants.checkVines hk env x y)
  if t == 80 then note s!"TileFrame({x},{y}): CheckCactus not ported"
  return true

/-- Hooks with the liquid-death tables and single-cell `KillTile`; a kill nested deeper than `depth`
(a kill whose framing kills again) is reported instead of run. -/
def objectHooksUpTo (env : Kill.Env) : Nat → Hooks
  | 0 => { liquidKills := Objects.liquidKills }
  | n + 1 => { liquidKills := Objects.liquidKills, killTile := fun x y => Objects.killTile (objectHooksUpTo env n) env x y,
               frameTile := fun x y => frameDispatch (objectHooksUpTo env n) env x y }

/-- `env` describes the nearest player and live critters (`Kill.Env`, default: none). -/
def objectHooks (env : Kill.Env := {}) : Hooks := objectHooksUpTo env 8

end Lean4Terria.OriginalLiquid
''' % (arr(d["waterDeath_uniform_true"]), arr(d["lavaDeath_uniform_true"]), arr(d["tileFrameImportant"]),
       "[" + ", ".join("(%d, %s)" % (t, v) for t, v in sorted(ws.items())) + "]",
       "[" + ", ".join("(%d, %s)" % (t, v) for t, v in sorted(ls.items())) + "]")
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "Lean4Terria", "OriginalLiquid", "Objects.lean"), "w").write(src)
print("ok")
