import Lean4Terria.OriginalSceneWaterStyle
import Lean4Terria.OriginalLiquidRender

/-! Replay of the captured vanilla scenarios (`replay/input.txt`, written by `gen_replay.py`).
For every frame it prints the Lean values of every field `compare.py` checks, plus two failure
columns:
* `oldWater`: cross-check, the shared `OriginalLiquidRender.waterStyle` table fed with this module's
  metrics and `bgStyle` (must agree with vanilla everywhere);
* `noDelayWater`: failure control, this module with `bgStyle := preferred` (no `DrawBG` transition);
* `bg14As5Water`: failure control, the earlier table that drew crimson desert (bgStyle 14) as 5.
Both failure controls must disagree with vanilla on some frame. -/

open Lean4Terria
open Lean4Terria.OriginalSceneWaterStyle

def b2n (b : Bool) : Nat := if b then 1 else 0
def f32 (s : String) : Float32 := Float32.ofBits s.toNat!.toUInt32
def f64 (s : String) : Float := Float.ofBits s.toNat!.toUInt64
def int (s : String) : Int := s.toInt!

def metricsLine (m : Metrics) : List String :=
  [toString m.tileCenter.1, toString m.tileCenter.2, toString m.center.1.toBits.toNat, toString m.center.2.toBits.toNat,
   toString m.holyTileCount, toString m.evilTileCount, toString m.bloodTileCount, toString m.snowTileCount,
   toString m.jungleTileCount, toString m.sandTileCount, toString m.oceanSandTileCount, toString m.desertSandTileCount,
   toString m.mushroomTileCount, toString m.honeyBlockCount, toString m.meteorTileCount, toString m.dungeonTileCount,
   toString m.shimmerTileCount, toString m.activeFountainColor] ++
  ([m.zoneSkyHeight, m.zoneOverworldHeight, m.belowSurface, m.zoneDirtLayerHeight, m.zoneRockLayerHeight,
    m.zoneUnderworldHeight, m.zoneCorrupt, m.zoneCrimson, m.zoneHallow, m.zoneJungle, m.zoneSnow, m.zoneDesert,
    m.zoneGlowshroom, m.zoneBeach].map fun b => toString (b2n b))

def main : IO Unit := do
  let dir := (← IO.getEnv "SWS_REPLAY_DIR").getD "."
  let lines ← IO.FS.lines (dir ++ "/input.txt")
  let mut out : Array String := #[]
  let mut name := ""
  let mut maxX : Int := 0
  let mut maxY : Int := 0
  let mut ws : Float := 0
  let mut rl : Float := 0
  let mut remix := false
  let mut infected := false
  let mut low := false
  let mut bgs : Backgrounds := {}
  let mut treeX : Array Int := #[]
  let mut box : Int × Int × Int × Int := (0, 0, 0, 0)
  let mut cells : Array SceneTile := #[]
  let mut st : State := {}
  let mut noDelay : State := {}
  let mut k := 0
  let mut i := 0
  while i < lines.size do
    let ws' := (lines[i]!.splitOn " ").filter (· ≠ "")
    i := i + 1
    match ws' with
    | ["SCEN", n] => name := n; k := 0
    | ["WORLD", a, b, c, d, e, f, g] =>
      maxX := int a; maxY := int b; ws := f64 c; rl := f64 d
      remix := e == "1"; infected := f == "1"; low := g == "1"
    | "BGS" :: vs =>
      let v := (vs.map int).toArray
      bgs := { treeBG1 := v[0]!, treeBG2 := v[1]!, treeBG3 := v[2]!, treeBG4 := v[3]!, corruptBG := v[4]!,
               crimsonBG := v[5]!, hallowBG := v[6]!, desertBG := v[7]!, jungleBG := v[8]!, oceanBG := v[9]!,
               snowBG := v[10]!, mushroomBG := v[11]! }
    | "TREEX" :: vs => treeX := (vs.map int).toArray
    | ["BOX", a, b, c, d] =>
      box := (int a, int b, int c, int d)
      let (x0, y0, x1, y1) := box
      cells := Array.replicate ((x1 - x0 + 1) * (y1 - y0 + 1)).toNat {}
    | ["CELLS", n] =>
      let (x0, y0, _, y1) := box
      let h := y1 - y0 + 1
      for j in [0:n.toNat!] do
        match ((lines[i + j]!.splitOn " ").map int) with
        | [x, y, a, t, l, lt, fx, fy] =>
          cells := cells.set! ((x - x0) * h + (y - y0)).toNat
            { active := a == 1, type := t.toNat, liquid := l.toNat, liquidType := lt.toNat, frameX := fx, frameY := fy }
        | _ => throw (IO.userError s!"bad cell line {i + j}")
      i := i + n.toNat!
    | ["BG0", a, b, c] =>
      st := { bg := { bgStyle := int a, bgDelay := int b, instantBGTransitionCounter := int c } }
      noDelay := st
    | ["FRAME", px, py, cpx, cpy, csx, csy, spx, sw, bm, dt] =>
      let (x0, y0, x1, y1) := box
      let h := y1 - y0 + 1
      let cs := cells
      let world : World :=
        { maxTilesX := maxX, maxTilesY := maxY, worldSurface := ws, rockLayer := rl, remixWorld := remix,
          infectedSeed := infected, skyblockLowTiles := low,
          tileAt := fun x y =>
            if x0 ≤ x && x ≤ x1 && y0 ≤ y && y ≤ y1 then some (cs[((x - x0) * h + (y - y0)).toNat]!) else some {} }
      let v : View := { center := playerCenter (f32 px, f32 py), scaledPosition := (f32 cpx, f32 cpy),
                        scaledSize := (f32 csx, f32 csy), screenPositionX := f32 spx, screenWidth := int sw }
      let bloodMoon := bm == "1"
      let dayTime := dt == "1"
      st := frame world bgs treeX st 0 v bloodMoon dayTime
      let m := st.metrics.get!
      let area := visualScanArea v.scaledPosition v.scaledSize
      let rawArea := areaToLight v.scaledPosition v.scaledSize
      let pref := preferredBGStyle m v.screenPositionX v.screenWidth treeX
      -- failure control 1: the shared OriginalLiquidRender table
      let oldWater := OriginalLiquidRender.waterStyle st.bg.bgStyle.toNat m.tileCenter.2 ws rl remix
        m.zoneGlowshroom (bloodMoon && !dayTime) (if m.activeFountainColor ≥ 0 then some m.activeFountainColor.toNat else none)
      -- failure control 2: no DrawBG transition
      let m2 := scan world noDelay.metrics 0 v.center (some area)
      let p2 := preferredBGStyle m2 v.screenPositionX v.screenWidth treeX
      noDelay := { metrics := some m2, bg := { bgStyle := p2 } }
      let noDelayWater := calculateWaterStyle world m2 p2 bloodMoon dayTime
      let fields := metricsLine m ++
        [toString rawArea.x, toString rawArea.y, toString rawArea.w, toString rawArea.h, toString pref,
         toString st.bg.bgStyle, toString st.bg.bgDelay, toString st.bg.instantBGTransitionCounter,
         toString st.waterStyle, toString (calculateWaterStyle world m st.bg.bgStyle bloodMoon dayTime true),
         toString oldWater, toString noDelayWater,
         toString (calculateWaterStyle world m (if st.bg.bgStyle == 14 then 7 else st.bg.bgStyle) bloodMoon dayTime)]
      out := out.push (String.intercalate " " (["R", name, toString k] ++ fields))
      k := k + 1
    | ["END"] => pure ()
    | l => throw (IO.userError s!"bad line {i}: {l}")
  IO.FS.writeFile (dir ++ "/lean_out.txt") (String.intercalate "\n" out.toList ++ "\n")
  IO.println s!"replayed {out.size} frames"

#eval main
