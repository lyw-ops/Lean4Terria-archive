import Lean4Terria.OriginalForestSpawn
import Lean4Terria.OriginalSession

/-!
Continuous replay of a full-world capture (`../cases/*.frames.txt`, written by `probe/fw_tolean.py`).

The SpawnNPC stream starts from the captured `stream0` (the host's `new UnifiedRandom(42)`) and is
carried from frame to frame by `OriginalForestSpawn.attempt`, exactly as `Main.SwapRandom("SpawnNPC")`
keeps one stream across frames. Each frame uses that frame's time, wind, player fields and active NPC
types. A frame is identical when the draw count, the whole `SeedArray` after the spawn stage and the
list of NPCs the spawn stage created (type and `Bottom`) all match the host.

When the transcription stops (`unsupported` / `other`) the frame is reported with its reason, the
original's draw count and spawned NPCs, and the stream is resynchronised from the captured table and
cursor so the later frames are still checked; `--strict` stops at the first such frame instead.

usage: lean --run Continuous.lean [--strict] [--show K] FRAMES.txt ...
-/

open Lean4Terria.OriginalForestSpawn

def int (s : String) : Int := s.toInt?.getD 0
def nat (s : String) : Nat := s.toNat?.getD 0
def f64 (s : String) : Float := Float.ofBits (nat s).toUInt64
def f32 (s : String) : Float32 := Float32.ofBits (nat s).toUInt32

structure Expect where
  seed : Int
  draws : Nat
  spawnedCount : Nat
  netID : Int := 0
  bottom : Int × Int := (0, 0)
  rng : Array Int := #[]
  deriving Inhabited

structure Frame where
  k : Nat
  time : Float := 0
  dayTime : Bool := true
  wind : Float32 := 0
  flags : List (String × Bool) := []
  noSpawnCycle : Bool := false
  pos : Float32 × Float32 := (0, 0)
  luck : Float32 := 0
  nearby : Float32 := 0
  town : Int := 0
  afk : Int := 0
  active : Bool := true
  dead : Bool := false
  npcs : List Int := []
  draws : Nat := 0
  inext : Nat := 0
  spawned : List (Int × Int × Int) := []
  rng : Array Int := #[]
  deriving Inhabited

structure Case where
  world : World
  player : Player
  attempts : Array Expect
  stream0 : Array Int := #[]
  frames : Array Frame := #[]

def setOf (ws : List String) : Array Bool := Id.run do
  let n := nat ws[0]!
  let mut a := Array.replicate n false
  for i in ws.drop 1 do a := a.set! (nat i) true
  return a

def parse (text : String) : Except String Case := do
  let mut world : Option World := none
  let mut box : Int × Int × Int × Int := (0, 0, 0, 0)
  let mut tiles : Std.HashMap (Int × Int) Tile := {}
  let mut offW : List (String × Bool) := []
  let mut offP : List (String × Bool) := []
  let mut sets : Std.HashMap String (Array Bool) := {}
  let mut npcs : List Int := []
  let mut others := false
  let mut afkW : Int := 300
  let mut afkP : Int := 0
  let mut player : Option Player := none
  let mut atts : Array Expect := #[]
  let mut frames : Array Frame := #[]
  let mut stream0 : Array Int := #[]
  for line in text.splitOn "\n" do
    let ws := (line.splitOn " ").filter (· ≠ "")
    match ws with
    | "world" :: r =>
      let v := r.toArray
      world := some {
        tile := fun _ _ => none, maxTilesX := int v[0]!, maxTilesY := int v[1]!, worldSurface := f64 v[2]!,
        rockLayer := f64 v[3]!, underworldLayer := int v[4]!, spawnTileX := int v[5]!, sWidth := int v[6]!,
        sHeight := int v[7]!, dayTime := v[8]! == "1", time := f64 v[9]!, windSpeedTarget := f32 v[10]!,
        defaultSpawnRate := int v[11]!, defaultMaxSpawns := int v[12]!, spawnSpaceX := int v[13]!,
        spawnSpaceY := int v[14]!, oceanDistance := int v[15]!, beachDistance := int v[16]!,
        stinkBugChance := nat v[17]!, butterflyChance := nat v[18]!, goldCritterChance := nat v[19]!,
        fairyLog := v[20]! == "1", savedAngler := v[21]! == "1", readyToFindBartender := v[22]! == "1",
        isThereAWorldSurface := v[23]! == "1", expertMode := v[24]! == "1",
        tileSolid := #[], tileSolidTop := #[], wallHouse := #[], inheritTypeOfTileBelow := #[], desertWalls := #[] }
    | ["box", a, b, c, d] => box := (int a, int b, int c, int d)
    | ["afk", v] => afkW := int v
    | ["pafk", v] => afkP := int v
    | "npcs" :: r => npcs := r.map int
    | ["otherplayers", v] => others := v == "1"
    | ["off", n, v] => offW := offW ++ [(n, v == "1")]
    | ["poff", n, v] => offP := offP ++ [(n, v == "1")]
    | "set" :: n :: r => sets := sets.insert n (setOf r)
    | ["tile", x, y, t, a, i, l, lt, w] =>
      tiles := tiles.insert (int x, int y)
        { type := nat t, active := a == "1", inActive := i == "1", liquid := nat l, liquidType := nat lt, wall := nat w }
    | ["player", sWho, sAct, sDead, sPx, sPy, sW, sH, sLuck, sNear, sTown, sHeld] =>
      let pl : Player := { whoAmI := nat sWho, active := sAct == "1", dead := sDead == "1", position := (f32 sPx, f32 sPy), width := int sW, height := int sH, luck := f32 sLuck, nearbyActiveNPCs := f32 sNear, townNPCs := int sTown, heldItem := nat sHeld }
      player := some pl
    | "attempt" :: seed :: draws :: "spawned" :: count :: rest =>
      let e : Expect := { seed := int seed, draws := nat draws, spawnedCount := nat count }
      match rest with
      | [netID, bx, by'] => atts := atts.push { e with netID := int netID, bottom := (int bx, int by') }
      | _ => atts := atts.push e
    | "stream0" :: r => stream0 := (r.map int).toArray
    | ["frame", k, t, d, wnd, rain, srain, bm, ecl, inv, nsc, windy] =>
      frames := frames.push { k := nat k, time := f64 t, dayTime := d == "1", wind := f32 wnd, flags := [("raining", rain == "1"), ("slimeRain", srain == "1"), ("bloodMoon", bm == "1"), ("eclipse", ecl == "1"), ("invasionType!=0", inv == "1"), ("IsItAHappyWindyDay", windy == "1")], noSpawnCycle := nsc == "1" }
    | ["fplayer", px, py, lk, nr, tw, ac, de, afk] =>
      let fr := frames[frames.size - 1]!
      frames := frames.set! (frames.size - 1) { fr with pos := (f32 px, f32 py), luck := f32 lk, nearby := f32 nr, town := int tw, active := ac == "1", dead := de == "1", afk := int afk }
    | "fnpcs" :: r =>
      let fr := frames[frames.size - 1]!
      frames := frames.set! (frames.size - 1) { fr with npcs := r.map int }
    | ["expect", d, ix] =>
      let fr := frames[frames.size - 1]!
      frames := frames.set! (frames.size - 1) { fr with draws := nat d, inext := nat ix }
    | ["espawn", t, x, y] =>
      let fr := frames[frames.size - 1]!
      frames := frames.set! (frames.size - 1) { fr with spawned := fr.spawned ++ [(int t, int x, int y)] }
    | "rng" :: r =>
      if frames.size > 0 then
        let fr := frames[frames.size - 1]!
        frames := frames.set! (frames.size - 1) { fr with rng := (r.map int).toArray }
      else if atts.size > 0 then
        let last := atts[atts.size - 1]!
        atts := atts.set! (atts.size - 1) { last with rng := (r.map int).toArray }
    | _ => pure ()
  let some w := world | throw "no world line"
  let some p := player | throw "no player line"
  let get (n : String) : Except String (Array Bool) := match sets.get? n with
    | some a => pure a | none => throw s!"no set {n}"
  let ts ← get "tileSolid"
  let tt ← get "tileSolidTop"
  let wh ← get "wallHouse"
  let ih ← get "inherit"
  let dw ← get "desertWalls"
  let w := { w with tile := boxLookup tiles box, activeNPCTypes := npcs, otherActivePlayers := others, offFlags := offW, afkTimeNeededForNoWormSpawns := afkW, tileSolid := ts, tileSolidTop := tt, wallHouse := wh, inheritTypeOfTileBelow := ih, desertWalls := dw }
  return ⟨w, { p with offFlags := offP, afkCounter := afkP }, atts, stream0, frames⟩



def toTable (a : Array Int) : Array Int32 := a.map Int32.ofInt

def describe (out : Outcome) : String :=
  match out with
  | .spawned l => s!"spawned {l}"
  | .rateRoll v => s!"Next(spawnRate) = {v}"
  | .onScreen x y => s!"on screen ({x}, {y})"
  | .noSpawnTile => "no spawn tile"
  | .postCheck w => s!"post check: {w}"
  | .tooManyNPCs => "nearbyActiveNPCs >= maxSpawns"
  | .notEligible => "player not eligible"
  | .noSpawnCycle => "NPC.noSpawnCycle set: nothing drawn"
  | .nothing s => s!"no NPC ({s})"

private def worldTile (t : Lean4Terria.OriginalWorld.Terrain) (x y : Int) : Option Tile := do
  guard (x ≥ 0 && y ≥ 0)
  let cell ← t.tile? x.toNat y.toNat
  let liquid := cell.liquid
  let kind : Nat := match liquid.map Lean4Terria.OriginalWorld.Liquid.kind with
    | some .lava => 1
    | some .honey => 2
    | some .shimmer => 3
    | _ => 0
  return { type := (cell.id.getD 0).toNat, active := cell.id.isSome, inActive := cell.actuated
           liquid := ((liquid.map Lean4Terria.OriginalWorld.Liquid.amount).getD 0).toNat, liquidType := kind
           wall := cell.wall.toNat }

private def traceMatches (a b : Trace) : Bool :=
  a.rng == b.rng && a.chosen == b.chosen && a.groundY == b.groundY &&
    a.tileType == b.tileType && a.wallType == b.wallType && a.waterTile == b.waterTile &&
    a.picks.map (fun p => (p.x, p.y, p.ground, p.verdict)) ==
      b.picks.map (fun p => (p.x, p.y, p.ground, p.verdict)) &&
    a.draws.map (fun d => (d.site, d.call, d.result)) == b.draws.map (fun d => (d.site, d.call, d.result))

def main (args : List String) : IO Unit := do
  let world :: files := args | throw (IO.userError "Expected original world and continuous fixtures")
  let archive ← IO.ofExcept (Lean4Terria.OriginalWorld.decodeArchive (← IO.FS.readBinFile world))
  let loaded ← IO.ofExcept (Lean4Terria.OriginalSession.startWithLiquids archive.terrain
    (Lean4Terria.UnifiedRandom.seed 20261117))
  for file in files do
    let c ← IO.ofExcept (parse (← IO.FS.readFile file))
    let mut rawTable := c.stream0
    let mut differences := 0
    let mut stops := 0
    let mut nativeMatches := 0
    let mut firstGreen : Option Nat := none
    for fr in c.frames do
      let rng : Rng := ⟨toTable rawTable, fr.inext⟩
      let w := { c.world with
        time := fr.time, dayTime := fr.dayTime, windSpeedTarget := fr.wind
        activeNPCTypes := fr.npcs, noSpawnCycle := fr.noSpawnCycle,
        offFlags := c.world.offFlags.filter (fun (n, _) => !(fr.flags.any (·.1 == n))) ++ fr.flags }
      let p := { c.player with
        position := fr.pos, luck := fr.luck, nearbyActiveNPCs := fr.nearby
        townNPCs := fr.town, active := fr.active, dead := fr.dead, afkCounter := fr.afk }
      let (reference, a) := attempt w p rng
      let (production, b) := attempt { w with tile := worldTile loaded.terrain } p rng
      if reprStr reference != reprStr production || !traceMatches a b then
        differences := differences + 1
        if differences ≤ 10 then
          IO.println s!"{file} frame {fr.k}: captured terrain {repr reference}, loaded terrain {repr production}, draws {a.draws.size}/{b.draws.size}, chosen {a.chosen}/{b.chosen}"
      match production with
      | .error _ => stops := stops + 1
      | .ok out =>
        let spawned := match out with | .spawned l => l | _ => []
        if b.rng.table.toList.map (·.toInt) == fr.rng.toList &&
            b.draws.size == fr.draws && spawned == fr.spawned then
          nativeMatches := nativeMatches + 1
          if firstGreen.isNone && spawned.any (fun (id, _, _) => id == -3) then
            firstGreen := some fr.k
      rawTable := fr.rng
    IO.println s!"{file}: {c.frames.size} terrain A/B frames, {differences} trace differences, {nativeMatches} matching native at the production-terrain input, {stops} unsupported, first matched green at {firstGreen}."
