import Lean4Terria.OriginalLightingRuntime

/-! Joint replay driver for `OriginalLightingRuntime` against the native desktop `Lighting.LightTiles`.

    JointLighting tiles WLD SCENARIO OUT   -- encoded native Tile fields of every scanned region
    JointLighting run   WLD SCENARIO OUT   -- the runtime's records, same format as JointProbe.cs

Scenario lines (shared with the native probe):
  seeds S A W        raw FastRandom seeds of scanner / active map / working map (fresh engine)
  statics D R        Main.mapDelay, Main.renderCount
  cam X Y W H        Main.screenPosition and screen size (ints; zoom 1, translation 0)
  sky R G B          Main.ColorOfTheSkies before ApplyColorOfTheSkiesToTiles
  clock D T          Main.dayTime (0/1), Main.time (int)
  blind B            Main.player[myPlayer].blind
  light I J R G B    Lighting.AddLight(int,int,r/256f,g/256f,b/256f) (not paused, netMode 0)
  step N             N times: GameUpdateCount++, Lighting.LightTiles(Main.GetAreaToLight())
  query              Lighting.GetColor over the visible tiles
-/
open Lean4Terria
open Lean4Terria.OriginalLightMap (Vector3 Rectangle FastRandom LightMap PerFrameLight DecayInputs)
open Lean4Terria.OriginalLightingEngine (MainStatics)
open Lean4Terria.OriginalLightingRuntime

def toks (s : String) : List String := (s.splitOn " ").filter (· ≠ "")
def pI (s : String) : Int := s.toInt?.getD 0
def b01 (b : Bool) : String := if b then "1" else "0"
def fb (f : Float32) : String := toString f.toBits.toNat
def vS (v : Vector3) : String := s!"{fb v.x} {fb v.y} {fb v.z}"
def rS (r : Rectangle) : String := s!"{r.x} {r.y} {r.width} {r.height}"
def lightsS (l : Array PerFrameLight) : String :=
  l.foldl (fun acc p => acc ++ s!" {p.x} {p.y} {vS p.color}") (toString l.size)
def fnvP : UInt64 := 1099511628211
def digest (m : LightMap) : UInt64 := Id.run do
  let mut h : UInt64 := 14695981039346656037
  for v in m.colors do
    h := (h ^^^ v.x.toBits.toUInt64) * fnvP
    h := (h ^^^ v.y.toBits.toUInt64) * fnvP
    h := (h ^^^ v.z.toBits.toUInt64) * fnvP
  for b in m.mask do
    h := (h ^^^ b.toUInt64) * fnvP
  return h
def mapS (m : LightMap) : String :=
  s!"M {m.nonVisiblePadding} {m.width} {m.height} {fb m.lightDecayThroughAir} {fb m.lightDecayThroughSolid} {fb m.lightDecayThroughCrackedBrick} {vS m.lightDecayThroughWater} {vS m.lightDecayThroughHoney} {m.random.seed} {m.colors.size} {m.mask.size} {digest m}"
def stateS (rt : Runtime) : String :=
  let s := rt.lighting
  let e := s.engine
  let main := rt.statics
  let upd := match main.updateMap with | none => "0 0 0 0 0" | some r => "1 " ++ rS r
  s!"E {e.state} {e.perFrameLightSwapUpdateCount} {rS e.activeProcessedArea} {rS e.workingProcessedArea} | {lightsS e.perFrameLights} | {lightsS e.oldPerFrameLights} | {s.scanner.random.seed} {b01 s.scanner.drawInvisibleWalls} | {main.mapDelay} {main.renderCount} {upd} | {fb rt.globalBrightness}"

structure Sim where
  rt : Runtime
  camera : Camera := ⟨(0, 0), (0, 0)⟩
  sky : UInt8 × UInt8 × UInt8 := (255, 255, 255)
  dayTime : Bool := true
  time : Float := 27000
  blind : Bool := false
  echo : Bool := false
  count : UInt32 := 100

def globals (w : World) (s : Sim) : Globals :=
  let (r, g, b) := s.sky
  { tileColor := tileColorOfSkies r g b, mouseTextColor := 255, discoR := 255, discoG := 0, discoB := 0
    demonTorch := 0, globalTimeWrappedHourly := 0, timeForVisualEffects := 0
    dayTime := s.dayTime, time := s.time, raining := false, sundialCooldown := 0, moondialCooldown := 0
    shimmerDarken := 0, liquidAlpha := #[1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    jellyfishCageMode := Array.replicate 75 0, netMode := 0, myPlayer := 0
    echoMonolith := s.echo, canSeeInvisibleBlocks := some false, localPlayerBlind := s.blind
    decay := { waterStyle := 0, nightVision := false, blind := s.blind, blackout := false, headcovered := false
               airLightDecay := 1, solidLightDecay := 1 }
    gameUpdateCount := s.count, isCapturing := false, mapEnabled := true
    sceneArea := ⟨0, 0, w.maxTiles.1, w.maxTiles.2⟩ }

def camOf (args : List String) : Camera :=
  match args.map pI with
  | [x, y, wd, ht] => ⟨(Float32.ofInt x, Float32.ofInt y), (Float32.ofInt wd, Float32.ofInt ht)⟩
  | _ => ⟨(0, 0), (0, 0)⟩

def fresh (seeds : List Int) (statics : MainStatics) : Runtime :=
  let sd (i : Nat) : FastRandom := ⟨(seeds.getD i 0).toNat.toUInt64⟩
  { lighting := { engine := OriginalLightMap.Engine.create (sd 1) (sd 2)
                  scanner := { random := sd 0, drawInvisibleWalls := false } }
    statics, globalBrightness := 1.2, scanRandom := UnifiedRandom.seed 0 }

def visible (c : Camera) : Int32 × Int32 × Int32 × Int32 :=
  let x0 := (c.position.1 / 16).toFloat.floor.toInt64.toInt32
  let y0 := (c.position.2 / 16).toFloat.floor.toInt64.toInt32
  let x1 := ((c.position.1 + c.size.1) / 16).toFloat.floor.toInt64.toInt32
  let y1 := ((c.position.2 + c.size.2) / 16).toFloat.floor.toInt64.toInt32
  (x0, y0, x1 - x0 + 1, y1 - y0 + 1)

def tileS (t : Sources) : String :=
  s!"{t.type},{t.wall},{t.liquid},{t.sTileHeader},{t.bTileHeader},{t.bTileHeader2},{t.bTileHeader3},{t.frameX},{t.frameY}"

def main (args : List String) : IO UInt32 := do
  let [mode, wld, scen, out] := args | IO.eprintln "usage"; return 2
  let terrain ← match OriginalWorld.decode (← IO.FS.readBinFile wld) with
    | .ok t => pure t
    | .error e => IO.eprintln e; return 2
  let lines := (← IO.FS.lines scen).toList.filter (fun l => !l.isEmpty && !l.startsWith "#")
  -- fixture edits (`edit X Y W H field value`): same edited terrain for the tile dump and the runtime
  let mut terrain := terrain
  for l in lines do
    match toks l with
    | ["edit", x, y, wd, ht, field, v] =>
      for i in [0:(pI wd).toNat] do
        for j in [0:(pI ht).toNat] do
          let cx := (pI x).toNat + i
          let cy := (pI y).toNat + j
          let t := (terrain.tile? cx cy).getD default
          let n := (pI v).toNat
          let t := match field with
            | "tilePaint" => { t with tilePaint := n.toUInt8 }
            | "wallPaint" => { t with wallPaint := n.toUInt8 }
            | "wall" => { t with wall := n.toUInt16 }
            | "actuated" => { t with actuated := n == 1 }
            | "invisibleBlock" => { t with invisibleBlock := n == 1 }
            | "invisibleWall" => { t with invisibleWall := n == 1 }
            | "lava" => { t with liquid := some ⟨.lava, n.toUInt8⟩ }
            | "honey" => { t with liquid := some ⟨.honey, n.toUInt8⟩ }
            | "water" => { t with liquid := some ⟨.water, n.toUInt8⟩ }
            | "tile" => { t with id := if n == 0 then none else some n.toUInt16 }
            | _ => t
          terrain := (terrain.replaceTile cx cy t).getD terrain
    | _ => pure ()
  let w : World := { terrain, frameOf := fun _ _ _ => none }
  let h ← IO.FS.Handle.mk out .writeNew
  h.putStrLn s!"W {w.maxTiles.1} {w.maxTiles.2}"
  if mode == "info" then
    let hd := terrain.header
    h.putStrLn s!"spawn {hd.spawnX} {hd.spawnY} surface {hd.surface} rock {hd.rockLayer}"
    return 0
  if mode == "tiles" then
    h.putStrLn s!"S {terrain.header.surface.toBits} {terrain.header.rockLayer.toBits}"
    for l in lines do
      match toks l with
      | "cam" :: rest =>
        match areaToLight (camOf rest) with
        | .error e => IO.eprintln (repr e); return 1
        | .ok a =>
          let r := a.inflate 30 30
          for i in [0:r.width.toNatClampNeg] do
            let x := r.x + Int32.ofNat i
            let mut cells : Array String := #[]
            for j in [0:r.height.toNatClampNeg] do
              match w.tile x (r.y + Int32.ofNat j) with
              | .ok (some t) => cells := cells.push (tileS t)
              | _ => cells := cells.push "-"
            h.putStrLn s!"T {x} {r.y} {cells.size} {" ".intercalate cells.toList}"
      | _ => pure ()
    h.putStrLn "Z"; return 0
  let mut sim : Sim := { rt := fresh [0, 0, 0] ⟨0, 99, none⟩ }
  let mut seeds : List Int := [0, 0, 0]
  for l in lines do
    h.putStrLn ("O " ++ l)
    match toks l with
    | ["seeds", a, b, c] =>
      seeds := [pI a, pI b, pI c]
      sim := { sim with rt := fresh seeds sim.rt.statics }
    | ["statics", d, r] =>
      sim := { sim with rt := { sim.rt with statics := { sim.rt.statics with mapDelay := Int32.ofInt (pI d), renderCount := Int32.ofInt (pI r) } } }
    | "cam" :: rest => sim := { sim with camera := camOf rest }
    | ["sky", r, g, b] => sim := { sim with sky := ((pI r).toNat.toUInt8, (pI g).toNat.toUInt8, (pI b).toNat.toUInt8) }
    | ["clock", d, t] => sim := { sim with dayTime := d == "1", time := Float.ofInt (pI t) }
    | ["blind", b] => sim := { sim with blind := b == "1" }
    | ["echo", b] => sim := { sim with echo := b == "1" }
    | "edit" :: _ => pure ()
    | ["light", i, j, r, g, b] =>
      let f (s : String) : Float32 := Float32.ofInt (pI s) / 256
      sim := { sim with rt := addLight sim.rt false 0 (Int32.ofInt (pI i)) (Int32.ofInt (pI j)) (f r) (f g) (f b) }
    | ["step", n] =>
      for _ in [0:(pI n).toNat] do
        sim := { sim with count := sim.count + 1 }
        match areaToLight sim.camera with
        | .ok a => h.putStrLn s!"A {rS a}"
        | .error e => h.putStrLn s!"A ex {repr e}"
        match lightTilesAt sim.rt w (globals w sim) sim.camera with
        | .error e => h.putStrLn s!"X ex {repr e}"
        | .ok (rt, o) =>
          sim := { sim with rt }
          h.putStrLn "X ok"
          h.putStrLn s!"I sceneMetrics={b01 o.updateSceneMetrics} minimapExports={o.minimapExports.size} scanRandomDraws={o.scanRandomDraws}"
        h.putStrLn (stateS sim.rt)
        h.putStrLn (mapS sim.rt.lighting.engine.activeLightMap)
        h.putStrLn (mapS sim.rt.lighting.engine.workingLightMap)
    | ["query"] =>
      let (x0, y0, wd, ht) := visible sim.camera
      let mut cells : Array String := #[]
      for i in [0:wd.toNatClampNeg] do
        for j in [0:ht.toNatClampNeg] do
          match packedColor sim.rt (x0 + Int32.ofNat i) (y0 + Int32.ofNat j) with
          | .ok p => cells := cells.push (String.ofList (Nat.toDigits 16 p.toNat))
          | .error _ => cells := cells.push "ex"
      h.putStrLn s!"Q {x0} {y0} {wd} {ht} {" ".intercalate cells.toList}"
    | _ => h.putStrLn "X unknown"
  h.putStrLn "Z"
  return 0
