import OriginalLiquid.Tables
import OriginalLiquid.UnifiedRandom

/-!
# Terraria 1.4.5.8 `Liquid` — hand port of the vanilla update (draft)

Transcribed from the IL of `TerrariaServer.exe` 1.4.5.8 (sha256 `513d8295…a1d1eaa`):
`Liquid.UpdateLiquid`, `Liquid.Update`, `Liquid.AddWater`, `Liquid.DelWater`, `LiquidBuffer.AddBuffer`,
`LiquidBuffer.DelBuffer`, `Liquid.LiquidCheck` / `LavaCheck` / `HoneyCheck` / `ShimmerCheck`,
`Liquid.GetLiquidMergeTypes`, and the liquid-queue side of `WorldGen.TileFrame` / `SquareTileFrame`.
IL listings: `.lake/original-liquid/native/il/`.

The state is a rectangular window ("box") of the world. Reads outside the box see an empty tile
and writes outside it are dropped; the probe scenarios keep every liquid cell at least one solid
tile away from the box edge, so vanilla never reaches beyond it either.

Branches that call into code this draft does not port (tile kills, `ReplaceTile`, grass burning,
alchemy / lily pad checks, panic mode, netcode) are recorded in `State.unsupported` instead of being
approximated silently; the merge-tile placement is modelled for the empty-cell case only.
-/

namespace OriginalLiquid

/-- One tile as far as liquids are concerned. `liquidType`: 0 water, 1 lava, 2 honey, 3 shimmer
(the two type bits of `Tile.bTileHeader`; they persist when `liquid` is 0). -/
structure Tile where
  type : Nat := 0
  active : Bool := false
  inActive : Bool := false
  halfBrick : Bool := false
  slope : Nat := 0
  liquid : Nat := 0
  liquidType : Nat := 0
  /-- `Tile.skipLiquid` (bTileHeader3 & 16) -/
  skip : Bool := false
  /-- `Tile.checkingLiquid` -/
  checking : Bool := false
  deriving BEq, Inhabited, Repr

namespace Tile
def nactive (t : Tile) : Bool := t.active && !t.inActive
/-- `nactive && tileSolid && !tileSolidTop`: the test repeated throughout `Liquid`. -/
def blocks (ignore : Bool) (t : Tile) : Bool := t.nactive && solid ignore t.type && !solidTop t.type
def water (t : Tile) : Bool := t.liquidType == 0
def lava (t : Tile) : Bool := t.liquidType == 1
def honey (t : Tile) : Bool := t.liquidType == 2
def shimmer (t : Tile) : Bool := t.liquidType == 3
def anyType (t : Tile) (k : Nat) : Bool := t.liquid > 0 && t.liquidType == k
end Tile

/-- `Main.liquid[i]` (a struct: x, y, kill, delay). -/
structure Entry where
  x : Int
  y : Int
  kill : Int := 0
  delay : Int := 0
  deriving BEq, Inhabited, Repr

structure Config where
  maxTilesX : Int := 4200
  maxTilesY : Int := 1200
  maxLiquid : Int := 25000
  maxLiquidBuffer : Int := 50000
  deriving Repr

def Config.underworldLayer (c : Config) : Int := c.maxTilesY - 200

structure State where
  cfg : Config := {}
  x0 : Int
  y0 : Int
  width : Nat
  height : Nat
  tiles : Array Tile
  /-- `Main.liquid`; slots at or beyond `numLiquid` keep stale values, as in the game. -/
  liquid : Array Entry := #[]
  numLiquid : Nat := 0
  /-- `Main.liquidBuffer` -/
  buffer : Array (Int × Int) := #[]
  numBuffer : Nat := 0
  wetCounter : Int := 0
  cycles : Int := 10
  curMaxLiquid : Int := 25000
  quickSettle : Bool := false
  quickFall : Bool := false
  stuck : Bool := false
  stuckCount : Int := 0
  stuckAmount : Int := 0
  panicMode : Bool := false
  panicCounter : Int := 0
  /-- `Main.rand` while `Main.SwapRandom("UpdateLiquid")` is active (`WorldGen.genRand` returns it). -/
  rng : UnifiedRandom
  /-- Number of `InternalSample` calls taken from `rng` (for comparison with the probe). -/
  draws : Nat := 0
  /-- `Liquid.tilesIgnoreWater` mode (true inside `UpdateLiquid`). -/
  ignore : Bool := false
  unsupported : Array String := #[]

abbrev M := StateM State

namespace State

def index? (s : State) (x y : Int) : Option Nat :=
  let dx := x - s.x0
  let dy := y - s.y0
  if dx < 0 || dy < 0 || dx ≥ s.width || dy ≥ s.height then none
  else some (dy.toNat * s.width + dx.toNat)

def tile (s : State) (x y : Int) : Tile :=
  match s.index? x y with
  | some i => s.tiles[i]!
  | none => {}

end State

def getTile (x y : Int) : M Tile := return (← get).tile x y

def modTile (x y : Int) (f : Tile → Tile) : M Unit :=
  modify fun s => match s.index? x y with
    | some i => { s with tiles := s.tiles.modify i f }
    | none => s

def setLiquid (x y : Int) (v : Nat) : M Unit := modTile x y fun t => { t with liquid := v % 256 }
def setLiquidType (x y : Int) (k : Nat) : M Unit := modTile x y fun t => { t with liquidType := k }
def setSkip (x y : Int) (b : Bool) : M Unit := modTile x y fun t => { t with skip := b }
def setChecking (x y : Int) (b : Bool) : M Unit := modTile x y fun t => { t with checking := b }

def note (msg : String) : M Unit := modify fun s => { s with unsupported := s.unsupported.push msg }

def entry (i : Nat) : M Entry := return (← get).liquid[i]!
def modEntry (i : Nat) (f : Entry → Entry) : M Unit :=
  modify fun s => { s with liquid := s.liquid.modify i f }

/-- `Math.Round((double)(float)(sum / d))` for the integer sums `Liquid.Update` builds. With
`d ∈ {2,3,4,5,7}` and `|sum| ≤ 1785` the float division never crosses a half, so this is exact
round-half-to-even of `sum / d`. -/
def roundDiv (sum : Int) (d : Nat) : Nat :=
  let q := sum / d
  let r := sum - q * d
  let q := if 2 * r > d then q + 1 else if 2 * r < d then q else if q % 2 == 0 then q else q + 1
  q.toNat

/-- `LiquidBuffer.AddBuffer(x, y)` -/
def addBuffer (x y : Int) : M Unit := do
  let s ← get
  if (s.numBuffer : Int) ≥ s.cfg.maxLiquidBuffer - 2 then return
  if (s.tile x y).checking then return
  setChecking x y true
  modify fun s =>
    let buf := if s.numBuffer < s.buffer.size then s.buffer.set! s.numBuffer (x, y) else s.buffer.push (x, y)
    { s with buffer := buf, numBuffer := s.numBuffer + 1 }

/-- `LiquidBuffer.DelBuffer(l)` -/
def delBuffer (l : Nat) : M Unit := modify fun s =>
  let n := s.numBuffer - 1
  { s with numBuffer := n, buffer := s.buffer.set! l s.buffer[n]! }

/-- `TileObjectData.CheckWaterDeath / CheckLavaDeath` are not ported: report a hit on an active,
non-blocking tile that has object data (anything other than plain blocks and platforms). -/
def deathCheckCovered (t : Tile) : Bool := t.type == 19 || t.type == 518 || solid false t.type

/-- `Liquid.AddWater(x, y)` -/
def addWater (x y : Int) : M Unit := do
  let s ← get
  if (s.index? x y).isNone then return          -- Main.tile[x, y] == null (outside the box)
  let t := s.tile x y
  if t.checking then return
  if x ≥ s.cfg.maxTilesX - 5 || y ≥ s.cfg.maxTilesY - 5 then return
  if x < 5 || y < 5 then return
  if t.liquid == 0 then return
  if t.nactive && solid s.ignore t.type && t.type != 546 && !solidTop t.type then return
  if (s.numLiquid : Int) ≥ s.curMaxLiquid - 1 then
    addBuffer x y
    return
  setChecking x y true
  setSkip x y false
  modify fun s =>
    let e : Entry := { x, y, kill := 0, delay := 0 }
    let arr := if s.numLiquid < s.liquid.size then s.liquid.set! s.numLiquid e else s.liquid.push e
    { s with liquid := arr, numLiquid := s.numLiquid + 1 }
  if t.active && !deathCheckCovered t then
    note s!"AddWater({x},{y}): CheckWaterDeath/CheckLavaDeath on tile type {t.type} not ported"

/-- Move a lily pad from `(x, y)` to `(x, ny)` as `CheckLilyPad` does (frames and paint are not
modelled; the new cell gets `active`, type 518, no half brick, slope 0; the old cell is cleared). -/
def moveLilyPad (x y ny : Int) : M Unit := do
  modTile x ny fun t => { t with active := true, type := 518, halfBrick := false, slope := 0 }
  modTile x y fun t => { t with active := false, type := 0 }

mutual
/-- `WorldGen.TileFrame(i, j)` as far as liquids see it: the bounds test, the `AddWater` call for a
tile holding liquid, and the `TileFrameImportant` → `CheckLilyPad` dispatch for type 518. Other
framing is not modelled. -/
partial def tileFrameLiquid (i j : Int) : M Unit := do
  let s ← get
  if !(i > 5 && j > 5 && i < s.cfg.maxTilesX - 5 && j < s.cfg.maxTilesY - 5) then return
  if (s.index? i j).isNone then return
  if (s.tile i j).liquid > 0 then addWater i j
  let t ← getTile i j
  if t.active && t.type == 518 then checkLilyPad i j

/-- `WorldGen.SquareTileFrame(i, j)`: `TileFrame` on the 3×3 block, column by column. -/
partial def squareTileFrameLiquid (i j : Int) : M Unit := do
  for dx in [(-1 : Int), 0, 1] do
    for dy in [(-1 : Int), 0, 1] do
      tileFrameLiquid (i + dx) (j + dy)

/-- `WorldGen.KillTile(x, y)` for a lily pad as the liquid state sees it: the cell is cleared and
`SquareTileFrame(x, y)` runs. The dropped item (no `UpdateLiquid` RNG draws on the probe) and
dust are not modelled. -/
partial def killLilyPad (x y : Int) : M Unit := do
  modTile x y fun t => { t with active := false, type := 0, inActive := false, halfBrick := false, slope := 0 }
  squareTileFrameLiquid x y

/-- `WorldGen.CheckLilyPad(x, y)` (single player). -/
partial def checkLilyPad (x y : Int) : M Unit := do
  let s ← get
  if (s.tile x y).liquidType != 0 then
    killLilyPad x y
    return
  -- find the ground below: first active solid non-solidTop tile, scanning down to maxTilesY - 50
  let mut y2 := y
  while true do
    let g := s.tile x y2
    if g.active && solid s.ignore g.type && !solidTop g.type then break
    if y2 < s.cfg.maxTilesY - 50 then y2 := y2 + 1 else break
  let ground := (s.tile x y2).type
  let frame : Int := if ground == 2 || ground == 477 then 0 else if ground == 109 || ground == 116 then 18
    else if ground == 60 then 36 else -1
  if frame < 0 then
    killLilyPad x y
    return
  let up := s.tile x (y - 1)
  if up.liquid > 0 && !up.active then
    moveLilyPad x y (y - 1)
    squareTileFrameLiquid x (y - 1)
    return
  if (s.tile x y).liquid != 0 then return
  let below := s.tile x (y + 1)
  if !below.active then
    moveLilyPad x y (y + 1)
    squareTileFrameLiquid x (y + 1)
  else if below.type != 19 && below.type != 427 && !(435 ≤ below.type && below.type ≤ 439) &&
      (!solid s.ignore below.type || solidTop below.type) then
    killLilyPad x y
end

/-- `Liquid.GetLiquidMergeTypes`: `(mergeTile, liquidMergeType)`. -/
def mergeTypes (t : Nat) (water lava honey shimmer : Bool) : Nat × Nat := Id.run do
  let mut tile := 56
  let mut merge := t
  if t != 0 && water then
    tile := match t with | 1 => 56 | 2 => 229 | 3 => 659 | _ => tile
    merge := 0
  if t != 1 && lava then
    tile := match t with | 0 => 56 | 2 => 230 | 3 => 659 | _ => tile
    merge := 1
  if t != 2 && honey then
    tile := match t with | 0 => 229 | 1 => 230 | 3 => 659 | _ => tile
    merge := 2
  if t != 3 && shimmer then
    tile := match t with | 0 | 1 | 2 => 659 | _ => tile
    merge := 3
  return (tile, merge)

/-- `Liquid.CreateLiquidMergeTile` outside world generation, for an empty target cell:
`KillTile` is a no-op, `PlaceTile(x, y, type, mute, forced)` makes the block, then
`SquareTileFrame(x, y, true)`. The frame-number draw `TileFrame` makes for the new block is taken
from the swapped `UpdateLiquid` stream (`placeDraws` is the number measured on vanilla). -/
def createMergeTile (x y : Int) (tileType : Nat) (placeDraws : Nat) : M Unit := do
  let t ← getTile x y
  if t.active then
    note s!"CreateLiquidMergeTile({x},{y}): ReplaceTile on active type {t.type} not ported"
    return
  modTile x y fun t => { t with active := true, type := tileType, inActive := false, halfBrick := false, slope := 0 }
  for _ in [:placeDraws] do
    modify fun s => { s with rng := (s.rng.next 0 3).2, draws := s.draws + 1 }
  squareTileFrameLiquid x y

def tileObsidianKillCovered (t : Tile) : Bool := !t.active

/-- `Liquid.LiquidCheck(x, y, thisLiquidType)` (contact between different liquids). -/
def liquidCheck (x y : Int) (k : Nat) (placeDraws : Nat) : M Unit := do
  let s ← get
  if !(x ≥ 1 && x < s.cfg.maxTilesX - 1 && y ≥ 1 && y < s.cfg.maxTilesY - 1) then return
  -- WorldGen.SolidTile(x, y, false): nactive, solid, !solidTop, !halfBrick, slope 0
  let c := s.tile x y
  if c.nactive && solid s.ignore c.type && !solidTop c.type && !c.halfBrick && c.slope == 0 then return
  let l := s.tile (x - 1) y
  let r := s.tile (x + 1) y
  let u := s.tile x (y - 1)
  let d := s.tile x (y + 1)
  if (l.liquid > 0 && l.liquidType != k) || (r.liquid > 0 && r.liquidType != k) || (u.liquid > 0 && u.liquidType != k) then
    let water := l.anyType 0 || r.anyType 0 || u.anyType 0
    let lava := l.anyType 1 || r.anyType 1 || u.anyType 1
    let honey := l.anyType 2 || r.anyType 2 || u.anyType 2
    let shimmer := l.anyType 3 || r.anyType 3 || u.anyType 3
    let mut sum := 0
    for (dx, dy) in [((-1 : Int), (0 : Int)), (1, 0), (0, -1)] do
      let n ← getTile (x + dx) (y + dy)
      if n.liquidType != k then
        sum := sum + n.liquid
        setLiquid (x + dx) (y + dy) 0
    let (tile, merge) := mergeTypes k water lava honey shimmer
    if sum < 24 || merge == k then return
    let c ← getTile x y
    if c.active && !tileObsidianKillCovered c then
      note s!"LiquidCheck({x},{y}): tileObsidianKill on active type {c.type} not ported"
      return
    setLiquid x y 0
    createMergeTile x y tile placeDraws
    return
  if d.liquid > 0 && d.liquidType != k then
    if c.active then note s!"LiquidCheck({x},{y}): container test on active type {c.type} not ported"
    if k != 0 && tileCut d.type && d.active then note s!"LiquidCheck({x},{y}): KillTile below not ported"
    if !d.active then
      if c.liquid < 24 then
        setLiquid x y 0
        setLiquidType x y 0
      else
        let (tile, merge) := mergeTypes k d.water d.lava d.honey d.shimmer
        let _ := merge
        setLiquid x y 0
        setLiquid x (y + 1) 0
        createMergeTile x (y + 1) tile placeDraws
    else
      note s!"LiquidCheck({x},{y}): tileObsidianKill below on active type {d.type} not ported"

/-- `Liquid.LavaCheck` in a running world (the desert branch is world-generation only). -/
def lavaCheck (x y : Int) (placeDraws : Nat) : M Unit := liquidCheck x y 1 placeDraws
def honeyCheck (x y : Int) (placeDraws : Nat) : M Unit := liquidCheck x y 2 placeDraws
def shimmerCheck (x y : Int) (placeDraws : Nat) : M Unit := liquidCheck x y 3 placeDraws

structure Options where
  /-- RNG draws per merge-tile placement (see `createMergeTile`). -/
  placeDraws : Nat := 0

/-- `Liquid.Update()` for `Main.liquid[i]`. -/
def update (o : Options) (i : Nat) : M Unit := do
  let e ← entry i
  let x := e.x
  let y := e.y
  let s ← get
  let ig := s.ignore
  let c := s.tile x y
  if c.blocks ig then
    modEntry i fun e => { e with kill := 999 }
    return
  let original := c.liquid
  if y > s.cfg.underworldLayer && c.liquidType == 0 && c.liquid > 0 then
    setLiquid x y (c.liquid - min 2 c.liquid)
  if (← getTile x y).liquid == 0 then
    modEntry i fun e => { e with kill := 999 }
    return
  let neighbours : List (Int × Int) := [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]
  if (← getTile x y).lava then
    lavaCheck x y o.placeDraws
    if !(← get).quickFall then
      if (← entry i).delay < 5 then
        modEntry i fun e => { e with delay := e.delay + 1 }
        return
      modEntry i fun e => { e with delay := 0 }
  else
    for (nx, ny) in neighbours do
      if (← getTile nx ny).lava then addWater nx ny
    if (← getTile x y).honey then
      honeyCheck x y o.placeDraws
      if !(← get).quickFall then
        if (← entry i).delay < 10 then
          modEntry i fun e => { e with delay := e.delay + 1 }
          return
        modEntry i fun e => { e with delay := 0 }
    else
      for (nx, ny) in neighbours do
        if (← getTile nx ny).honey then addWater nx ny
      if (← getTile x y).shimmer then
        shimmerCheck x y o.placeDraws
      else
        for (nx, ny) in neighbours do
          if (← getTile nx ny).shimmer then addWater nx ny
  -- falling
  let d ← getTile x (y + 1)
  let c ← getTile x y
  if !(d.blocks ig) && (d.liquid == 0 || d.liquidType == c.liquidType) && d.liquid < 255 then
    let num := min (255 - d.liquid) c.liquid
    let flag := num == 1 && c.liquid == 255
    if !flag then setLiquid x y (c.liquid - num)
    setLiquid x (y + 1) (d.liquid + num)
    setLiquidType x (y + 1) c.liquidType
    addWater x (y + 1)
    setSkip x (y + 1) true
    setSkip x y true
    if (← get).quickSettle && (← getTile x y).liquid > 250 then
      setLiquid x y 255
    else if !flag then
      addWater (x - 1) y
      addWater (x + 1) y
  -- spreading
  let c ← getTile x y
  if c.liquid > 0 then
    let kind := c.liquidType
    let side (dir : Int) : M (Bool × Bool) := do
      let n1 ← getTile (x + dir) y
      if n1.blocks ig then return (false, true)
      if n1.liquid > 0 && n1.liquidType != kind then return (false, true)
      let n2 ← getTile (x + 2 * dir) y
      if n2.blocks ig then return (true, false)
      if n2.liquid == 0 then return (true, false)
      if n2.liquid > 0 && n2.liquidType != kind then return (true, false)
      return (true, true)
    let (fL, fL2) ← side (-1)
    let (fR, fR2) ← side 1
    let num13 : Int := if c.liquid < 3 then -1 else 0
    let (fL2, fR2) := if c.liquid > 250 then (false, false) else (fL2, fR2)
    let third (dir : Int) : M Bool := do
      let n ← getTile (x + 3 * dir) y
      if n.blocks ig then return false
      if n.liquid == 0 then return false
      if n.liquidType != kind then return false
      return true
    let liq (dx : Int) : M Int := return ((← getTile (x + dx) y).liquid : Int)
    -- set neighbour's type; if it differs (`orCentre`: or the centre differs) store and queue
    let pushTo (dx : Int) (num : Nat) (orCentre : Bool) : M Bool := do
      setLiquidType (x + dx) y kind
      let n ← getTile (x + dx) y
      let cc ← getTile x y
      if n.liquid != num || (orCentre && cc.liquid != num) then
        setLiquid (x + dx) y num
        addWater (x + dx) y
        return false
      return true
    let recheck (dx : Int) (num : Nat) : M Unit := do
      if (← getTile (x + dx) y).liquid != num || (← getTile x y).liquid != num then addWater (x + dx) y
    if fL && fR then
      if fL2 && fR2 then
        let fL3 ← third (-1)
        let fR3 ← third 1
        if fL3 && fR3 then
          let sum := (← liq (-1)) + (← liq 1) + (← liq (-2)) + (← liq 2) + (← liq (-3)) + (← liq 3) + (← liq 0) + num13
          let num := roundDiv sum 7
          let mut same := 0
          for dx in [(-1 : Int), 1, -2, 2, -3, 3] do
            if (← pushTo dx num false) then same := same + 1
          for dx in [(-1 : Int), 1, -2, 2, -3, 3] do
            recheck dx num
          if !(same == 6 && (← getTile x (y - 1)).liquid > 0) then setLiquid x y num
        else
          let sum := (← liq (-1)) + (← liq 1) + (← liq (-2)) + (← liq 2) + (← liq 0) + num13
          let num := roundDiv sum 5
          let mut same := 0
          for dx in [(-1 : Int), 1, -2, 2] do
            if (← pushTo dx num false) then same := same + 1
          for dx in [(-1 : Int), 1, -2, 2] do
            recheck dx num
          if !(same == 4 && (← getTile x (y - 1)).liquid > 0) then setLiquid x y num
      else if fL2 then
        let sum := (← liq (-1)) + (← liq 1) + (← liq (-2)) + (← liq 0) + num13
        let num := roundDiv sum 4
        for dx in [(-1 : Int), 1, -2] do
          let _ ← pushTo dx num true
        setLiquid x y num
      else if fR2 then
        let sum := (← liq (-1)) + (← liq 1) + (← liq 2) + (← liq 0) + num13
        let num := roundDiv sum 4
        for dx in [(-1 : Int), 1, 2] do
          let _ ← pushTo dx num true
        setLiquid x y num
      else
        let sum := (← liq (-1)) + (← liq 1) + (← liq 0) + num13
        let mut num := roundDiv sum 3
        if num == 254 then
          let (v, rng') := (← get).rng.next 0 30
          modify fun s => { s with rng := rng', draws := s.draws + 1 }
          if v == 0 then num := 255
        for dx in [(-1 : Int), 1] do
          let _ ← pushTo dx num false
        setLiquid x y num
    else if fL || fR then
      let dx : Int := if fL then -1 else 1
      let sum := (← liq dx) + (← liq 0) + num13
      let num := roundDiv sum 2
      if (← getTile (x + dx) y).liquid != num then setLiquid (x + dx) y num
      setLiquidType (x + dx) y kind
      if (← getTile x y).liquid != num || (← getTile (x + dx) y).liquid != num then addWater (x + dx) y
      setLiquid x y num
  -- kill bookkeeping
  let now := (← getTile x y).liquid
  if now != original then
    if now == 254 && original == 255 then
      if (← get).quickSettle then setLiquid x y 255
      modEntry i fun e => { e with kill := e.kill + 1 }
      return
    addWater x (y - 1)
    modEntry i fun e => { e with kill := 0 }
  else
    modEntry i fun e => { e with kill := e.kill + 1 }

def openTo (ig : Bool) (t : Tile) : Bool := !(t.blocks ig)

/-- `Liquid.DelWater(l)` -/
def delWater (o : Options) (l : Nat) : M Unit := do
  let e ← entry l
  let x := e.x
  let y := e.y
  let ig := (← get).ignore
  let l0 ← getTile (x - 1) y
  let r0 ← getTile (x + 1) y
  let d0 ← getTile x (y + 1)
  let c0 ← getTile x y
  let mut keep := false
  if c0.liquid < 2 then
    setLiquid x y 0
    if l0.liquid < 2 then setLiquid (x - 1) y 0 else addWater (x - 1) y
    if r0.liquid < 2 then setLiquid (x + 1) y 0 else addWater (x + 1) y
  else if c0.liquid < 20 then
    if (l0.liquid < c0.liquid && openTo ig l0) || (r0.liquid < c0.liquid && openTo ig r0) ||
        (d0.liquid < 255 && openTo ig d0) then
      setLiquid x y 0
  else if d0.liquid < 255 && openTo ig d0 && !(← get).stuck && openTo ig c0 then
    keep := true
  if keep then
    modEntry l fun e => { e with kill := 0 }
    return
  let c ← getTile x y
  if c.liquid < 250 && (← getTile x (y - 1)).liquid > 0 then addWater x (y - 1)
  let c ← getTile x y
  if c.liquid == 0 then
    setLiquidType x y 0
  else
    let r ← getTile (x + 1) y
    if r.liquid > 0 && r.liquid < 250 && openTo ig r && c.liquid != r.liquid then addWater (x + 1) y
    let l ← getTile (x - 1) y
    let c ← getTile x y
    if l.liquid > 0 && l.liquid < 250 && openTo ig l && c.liquid != l.liquid then addWater (x - 1) y
    let c ← getTile x y
    if c.lava then
      lavaCheck x y o.placeDraws
      for i in [x - 1, x, x + 1] do
        for j in [y - 1, y, y + 1] do
          let t ← getTile i j
          if t.active && [2, 23, 109, 199, 477, 492, 60, 70, 661, 662].contains t.type then
            note s!"DelWater({x},{y}): lava burning grass at ({i},{j}) not ported"
    else if c.honey then honeyCheck x y o.placeDraws
    else if c.shimmer then shimmerCheck x y o.placeDraws
  modify fun s => { s with numLiquid := s.numLiquid - 1 }
  let e ← entry l
  setChecking e.x e.y false
  let last ← entry (← get).numLiquid
  modEntry l fun e => { e with x := last.x, y := last.y, kill := last.kill }
  let c ← getTile x y
  if [82, 83, 84].contains c.type then
    note s!"DelWater({x},{y}): CheckAlch on type {c.type} not ported"
  else if c.type == 518 then
    if (← get).quickFall then checkLilyPad x y
    else if (← getTile x (y + 1)).liquid < 255 || (← getTile x (y - 1)).liquid > 0 then squareTileFrameLiquid x y
    else checkLilyPad x y

/-- `Liquid.UpdateLiquid()` in single player (`Main.netMode == 0`, not generating). -/
def updateLiquid (o : Options := {}) : M Unit := do
  modify fun s => { s with ignore := true }
  let s ← get
  if !s.panicMode then
    -- `(double)numLiquidBuffer >= (double)maxLiquidBuffer * 0.9` (exact for the default 50000)
    if (s.numBuffer : Int) * 10 ≥ s.cfg.maxLiquidBuffer * 9 then
      modify fun s => { s with panicCounter := s.panicCounter + 1 }
      if (← get).panicCounter > 3600 then note "UpdateLiquid: StartPanic not ported"
    else
      modify fun s => { s with panicCounter := 0 }
  if (← get).panicMode then
    note "UpdateLiquid: panic mode (QuickWater) not ported"
    return
  modify fun s => { s with quickFall := s.quickSettle, wetCounter := s.wetCounter + 1 }
  let s ← get
  let num3 := s.curMaxLiquid / s.cycles
  let num4 := num3 * (s.wetCounter - 1)
  let mut num5 := num3 * s.wetCounter
  if s.wetCounter == s.cycles then num5 := s.numLiquid
  if num5 > s.numLiquid then
    num5 := s.numLiquid
    modify fun s => { s with wetCounter := s.cycles }
  if num4 < num5 then
    for k in [num4.toNat : num5.toNat] do
      if (← get).quickFall then
        modEntry k fun e => { e with delay := 10 }
        update o k
        let e ← entry k
        setSkip e.x e.y false
      else
        let e ← entry k
        if (← getTile e.x e.y).skip then setSkip e.x e.y false
        else update o k
  let s ← get
  if s.wetCounter ≥ s.cycles then
    modify fun s => { s with wetCounter := 0 }
    let mut k : Int := (← get).numLiquid - 1
    while k ≥ 0 do
      let e ← entry k.toNat
      if e.kill ≥ 8 then
        if (← getTile e.x e.y).liquid == 254 then setLiquid e.x e.y 255
        delWater o k.toNat
      k := k - 1
    let s ← get
    let n := min (s.curMaxLiquid - (s.curMaxLiquid - s.numLiquid)) s.numBuffer
    for _ in [:n.toNat] do
      let (bx, by_) := (← get).buffer[0]!
      setChecking bx by_ false
      addWater bx by_
      delBuffer 0
    let s ← get
    let nl : Int := s.numLiquid
    if nl > 0 && nl > s.stuckAmount - 50 && nl < s.stuckAmount + 50 then
      modify fun s => { s with stuckCount := s.stuckCount + 1 }
      if (← get).stuckCount ≥ 10000 then
        modify fun s => { s with stuck := true }
        let mut j : Int := (← get).numLiquid - 1
        while j ≥ 0 do
          delWater o j.toNat
          j := j - 1
        modify fun s => { s with stuck := false, stuckCount := 0 }
    else
      modify fun s => { s with stuckCount := 0, stuckAmount := nl }
  modify fun s => { s with ignore := false }

end OriginalLiquid
