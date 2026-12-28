#!/usr/bin/env python3
"""Sanity.lean: structural checks of the IL-only parts (sprites, behindTile, screenDrawArea, fadeLiquidAlpha,
liquidPasses) on the replay scenes. Not a vanilla comparison: these run only in the client."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(HERE, "RenderReplay.lean")).read()
s = s[:s.index("#eval show IO Unit from do")]
s += r'''
def buildGrid (terrain : OriginalWorld.Terrain) (sc : Scene) : Grid := Id.run do
  let mut t := terrain
  for (x, y, id, active, half, slope) in sc.tiles do
    let shape : OriginalWorld.TileShape := if half then .halfBlock else if slope > 0 then .slope slope.toUInt8 else .full
    let tile : OriginalWorld.Tile := if active then { id := some id.toUInt16, frame := some (0, 0), shape := shape } else {}
    t := (t.replaceTile x y tile).getD t
  for (x, y, wall) in sc.walls do
    let old := (t.tile? x y).getD default
    t := (t.replaceTile x y { old with wall := wall.toUInt16 }).getD t
  for (x, y, amount, kind) in sc.liquids do
    let old := (t.tile? x y).getD default
    let liquid := if amount == 0 then none else some { kind := kindOf kind, amount := amount.toUInt8 }
    t := (t.replaceTile x y { old with liquid }).getD t
  return Grid.ofTerrain t OriginalTileRules.collision

#eval show IO Unit from do
  let bytes ← IO.FS.readBinFile ".lake/original-liquid-render/1.4.5.8/probe/source/seed42_small.wld"
  let terrain ← IO.ofExcept ((OriginalWorld.decode bytes).mapError IO.userError)
  let ws := terrain.header.surface
  let mut bad := 0
  let mut nSprites := 0
  let mut nPartial := 0
  for sc in scenes do
    if !sc.second.isEmpty then continue
    let grid := buildGrid terrain sc
    let (x, y, w, h) := sc.box
    let p := prepare grid ws x y w h
    let visible := p.draw.foldl (fun n d => if d.isVisible then n + 1 else n) 0
    -- every animation row, both clocks: water_N is 48 x 1360 (16 rows of 80 px, surface row at 1280)
    for af in [0:16] do
      let clock : Clock := { animationFrame := af, waterfallAnimationFrame := (af * 7) % 16 }
      let ss := sprites p clock 0 1 1
      if ss.size != visible then
        bad := bad + 1
        IO.println s!"  {sc.name}: {ss.size} sprites, {visible} visible draw cells"
      for sp in ss do
        if sp.srcX < 0 || sp.srcY < 0 || sp.srcX + sp.srcW > 48 || sp.srcY + sp.srcH > 1360 || sp.opacity > 1 || sp.type == 3 then
          bad := bad + 1
          IO.println s!"  {sc.name}: sprite out of water_N {repr sp}"
      nSprites := nSprites + ss.size
    let mut lines := #[]
    for col in [0:w] do
      for row in [0:h] do
        let tx := x + col
        let ty := y + row
        let ps := behindTile grid ws tx ty false 0 (fun i => if i == 0 then 1 else 0) 1
        for q in ps do
          nPartial := nPartial + 1
          let texW : Int := if q.slopeTexture then 72 else 306
          -- vanilla's own default rectangle (0, 4, 16, 16) reaches 4 px past the 16 px texture
          if q.srcX < 0 || q.srcX + q.srcW > texW || q.srcY < 0 || q.srcY + q.srcH > 20 || q.srcW > 16 then
            bad := bad + 1
            IO.println s!"  {sc.name} ({tx},{ty}): partial out of texture {repr q}"
          lines := lines.push s!"({tx},{ty}) tex {q.texture}{if q.slopeTexture then " slope" else ""} src ({q.srcX},{q.srcY},{q.srcW},{q.srcH}) pos ({q.posX - tx * 16},{q.posY - ty * 16}) scales {q.colorScales.toList.map fb} top0 {q.topZeroed}"
    if sc.name == "w_half_slope" || sc.name == "w_half_slope_low" then
      IO.println s!"{sc.name} behindTile:"
      for l in lines do IO.println s!"  {l}"
  -- screen area: camera at the seed42 spawn, 1920 x 1080, offScreenRange 192
  let area := screenDrawArea (2100 * 16) (300 * 16) 1920 1080 192 true terrain.header.width terrain.header.height
  IO.println s!"screenDrawArea 1920x1080 at (33600,4800), offScreenRange 192: {area}"
  if area != (2087, 287, 147, 97) then
    bad := bad + 1
    IO.println "  unexpected area"
  -- water style change 0 -> 2: five fades, both styles drawn while 0 fades out
  let mut alpha : Array Float32 := #[1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
  for i in [0:6] do
    alpha := fadeLiquidAlpha 2 alpha
    let passes := (liquidPasses 2 alpha false).toList.map fun (st, a, single) => s!"({st} {fb a} {single})"
    IO.println s!"fade {i+1}: alpha0 {fb alpha[0]!} alpha2 {fb alpha[2]!} passes {passes}"
  -- background walk over the w_half_slope box: every per-tile draw shows up once, in row order
  let some sc := scenes.find? (·.name == "w_half_slope") | throw (IO.userError "no scene")
  let grid := buildGrid terrain sc
  let (bx, by_, bw, bh) := sc.box
  let walk := behindTiles grid ws (bx + 2, by_, bw - 4, bh - 4) 0 (fun i => if i == 0 then 1 else 0) 1
  let mut direct := 0
  for y in [by_.toNat:(by_ + bh).toNat] do
    for x in [bx.toNat:(bx + bw).toNat] do
      direct := direct + (behindTile grid ws x y false 0 (fun i => if i == 0 then 1 else 0) 1 false 0).size
  IO.println s!"behindTiles walk over w_half_slope: {walk.size} draws, per-tile calls over the same cells: {direct}"
  if walk.size != direct then bad := bad + 1
  IO.println s!"sprites checked {nSprites}, partial draws {nPartial}"
  IO.println s!"SANITY {if bad == 0 then "OK" else s!"FAIL {bad}"}"
'''
open(os.path.join(HERE, "Sanity.lean"), "w").write(s)
print("Sanity.lean")
